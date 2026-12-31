"""Picco in Gioco HDR: Kodi usa la calibrazione dell'Xbox? La TV guarda i metadati? Dove la luce smette di salire? (ADR 0048)

Uso, anche a metà serata: python tools/v0/picco_gioco_hdr.py out/picco-gioco-hdr

Cartelle: a, b, c, d, e, f (fase 1), g e h (video 9, solo se c o f cambia) e picco-400 … picco-4000 (fase 2, solo tabella). Una cattura da rifare si sposta altrove.
Tutti i video 5k hanno le stesse immagini e lo stesso preambolo: li distingue solo video.txt, il nome letto sullo schermo
(cattura.py --video). I rapporti sono MISURATI; qui non ci sono nits misurati: quelli scritti sono i nominali dei gradini."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import m5b_saturazione_hdr as h

HERE = Path(__file__).parent
SEQUENCES = {s["file"]: s for f in (HERE.parents[1] / "patterns/manifest.json", HERE / "video-kodi.json", HERE / "picco-kodi.json")
             for s in json.loads(f.read_text(encoding="utf-8"))["sequences"]}
FIVE, SIX, NINE = "5k-scala-pq-kodi.mp4", "6-scala-pq-m10000.mp4", "9-scala-pq-m10000-cll402.mp4"
EXPECTED = {"a": FIVE, "b": FIVE, "c": SIX, "d": FIVE, "e": FIVE, "f": SIX, "g": NINE, "h": NINE,
            **{f"picco-{n}": f"5k-picco-{n}-nits.mp4" for n in (400, 600, 800, 1200, 2000, 4000)}}
PAIRS = {("a", "d"): "Kodi usa la calibrazione dell'Xbox?", ("a", "c"): "Game HDR acceso, la TV guarda i metadati?",
         ("e", "f"): "Game HDR spento, la TV guarda i metadati?"}
WHICH = {("a", "g"): "a contro c", ("e", "h"): "e contro f"}  # il video 9 cambia solo il picco: serve se il 6 ha cambiato
MEANING = {"CAMBIA": "La TV guarda il picco del mastering.", "NON CAMBIA": "La TV guarda MaxCLL o MaxFALL: le sei copie non servono."}
# Regole dell'autore (ADR 0048), scritte prima delle catture. Si giudica il verde, come tutte le curve finora.
REPEAT_MAX, CHANGE_MIN, TOP_RISE = 0.02, 0.04, 0.02
JUDGED_TO = 1005  # il gradino a 1000 nits vale 1004,192


def read(folder, name):
    """{nits nominali: S del verde}, nan se il gradino non è leggibile. Errore se il video non è quello previsto."""
    note = folder / "video.txt"
    assert note.exists(), f"{folder}: manca video.txt con il nome letto sullo schermo"
    shown = note.read_text(encoding="utf-8").strip()
    assert shown == EXPECTED[name], f"{folder}: sullo schermo c'era {shown}, serviva {EXPECTED[name]}"
    return {n: float(s[1]) for n, s in h.read_levels(folder, SEQUENCES[shown]["id"]).items()}


def change(one, two):
    return {n: two[n] / one[n] - 1 for n in one}


def largest(diff):
    n = max(diff, key=lambda k: abs(diff[k]))
    return f"{diff[n]:+.1%} a {n:.0f} nits"


def top(levels):
    """Primo gradino dopo il quale la luce non sale più di oltre il 2%; None se sale fino all'ultimo o non si legge tutto."""
    s = np.array(list(levels.values()))
    if not np.isfinite(s).all():
        return None
    return next((n for i, n in enumerate(list(levels)[:-1]) if s[i + 1:].max() <= s[i] * (1 + TOP_RISE)), None)


def verdicts(caps):
    """[(prova, esito, testo)]"""
    diff = change(caps["a"], caps["b"]) if {"a", "b"} <= caps.keys() else None
    if diff is None:
        out = [("RIPETIBILITÀ", "MANCA", "servono a e b")]
    elif not np.isfinite(list(diff.values())).all():
        out = [("RIPETIBILITÀ", "FAIL", "un gradino non è leggibile")]
    else:
        ok = max(map(abs, diff.values())) <= REPEAT_MAX
        out = [("RIPETIBILITÀ", "PASS" if ok else "FAIL", f"b contro a, massimo {largest(diff)} (limite {REPEAT_MAX:.0%})")]
    for (one, two), question in {**PAIRS, **dict.fromkeys(WHICH, "Quale metadato?")}.items():
        name = f"{one} contro {two}"
        before = WHICH.get((one, two))
        if before and next(r for n, r, _ in out if n == before) != "CAMBIA":
            continue
        if out[0][1] != "PASS":
            out.append((name, "NESSUN VERDETTO", question))
        elif not {one, two} <= caps.keys():
            out.append((name, "MANCA", question + (f" Cattura {two} da fare subito, video {NINE}" if before else "")))
        else:
            diff = change(caps[one], caps[two])
            low, high = ({n: d for n, d in diff.items() if (n <= JUDGED_TO) == side} for side in (True, False))
            if not np.isfinite(list(diff.values())).all():
                out.append((name, "DA RIFARE", "un gradino non è leggibile"))
                continue
            result = "CAMBIA" if max(map(abs, low.values())) > CHANGE_MIN else "NON CAMBIA"
            text = f"{question} Da 100 a 1000 nits: {largest(low)} (limite {CHANGE_MIN:.0%}). INFO, oltre 1000 nits: {largest(high)}"
            out.append((name, result, f"{MEANING[result]} {text}" if before else text))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    found = {p.name for p in root.iterdir() if p.is_dir()}
    assert found <= EXPECTED.keys(), f"cartelle non previste: {sorted(found - EXPECTED.keys())}"
    caps = {}
    for name in EXPECTED:
        if name not in found:
            continue
        try:
            caps[name] = read(root / name, name)
        except (AssertionError, FileNotFoundError) as e:
            print(f"{name}: DA RIFARE, {e}")
    base = caps.get("a", {})
    for name, levels in caps.items():
        white = levels[203.703]
        print(f"\n{name}: {EXPECTED[name]}\n  gradino | luce / 203 della stessa cattura (MISURATO) | contro a")
        for n, s in levels.items():
            print(f"  {n:7.0f} | {s / white:7.3f} | {f'{s / base[n] - 1:+.1%}' if base else '-'}")
        n = top(levels)
        print("  La luce " + ("sale fino all'ultimo gradino, o un gradino non è leggibile" if n is None else
                              f"non sale più di oltre il {TOP_RISE:.0%} dal gradino a {n:.0f} nits"))
    print()
    for name, result, text in verdicts(caps):
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
