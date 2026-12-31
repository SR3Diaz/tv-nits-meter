"""Regola O3 di CONSTRAINTS.md: nessuna accuratezza dichiarata senza un riferimento a docs/validation/.

Uso: python scripts/honesty-check.py [file ...]
Senza argomenti controlla README.md, app/src/main/res/values*/strings.xml e fastlane/**/*.txt.
Uscita: 0 pulito, 1 righe da correggere (elencate), 2 file illeggibile.
"""

import re
import sys
from pathlib import Path

# Ogni regola è una riga: una riga di testo fallisce se una di queste la trova.
RULES = [
    re.compile(r"±"),
    re.compile(r"\baccura\w*", re.IGNORECASE),
    re.compile(r"\bprecis\w*", re.IGNORECASE),
]
PERCENT = re.compile(r"\d+(?:[.,]\d+)?\s?%")
ERROR_WORD = re.compile(r"\berror\w*", re.IGNORECASE)
MAX_GAP = 40  # caratteri tra la percentuale e la parola "errore"/"error"
EXEMPT = "docs/validation/"


def _percent_near_error(line):
    for p in PERCENT.finditer(line):
        for e in ERROR_WORD.finditer(line):
            gap = max(p.start(), e.start()) - min(p.end(), e.end())
            if gap <= MAX_GAP:
                return True
    return False


def check_text(text):
    """Restituisce [(numero di riga, riga)] delle righe che dichiarano un'accuratezza."""
    bad = []
    for n, line in enumerate(text.splitlines(), start=1):
        if EXEMPT in line:
            continue
        if any(r.search(line) for r in RULES) or _percent_near_error(line):
            bad.append((n, line))
    return bad


def default_files(root):
    root = Path(root)
    files = [root / "README.md"] if (root / "README.md").exists() else []
    files += sorted(root.glob("app/src/main/res/values*/strings.xml"))
    files += sorted(root.glob("fastlane/**/*.txt"))
    return files


def main(argv):
    paths = [Path(a) for a in argv] or default_files(Path.cwd())
    found = False
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"impossibile leggere {path}: {exc}", file=sys.stderr)
            return 2
        for n, line in check_text(text):
            print(f"{path.as_posix()}:{n}: {line.strip()}")
            found = True
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # la console di Windows (cp1252) non stampa δ e simili
    sys.exit(main(sys.argv[1:]))
