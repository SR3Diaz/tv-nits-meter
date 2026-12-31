"""Una cattura dell'app della v0 con i tempi della M5b, copiata sul PC.

Uso: python tools/v0/cattura.py <cartella nuova> <secondi>      (per esempio out/m5b-saturazione-hdr/film-1 185)
Premi Play entro 15 secondi da "PLAY ORA". Uscita: 0 cattura buona, 1 da rifare."""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ADB = Path(os.environ.get("LOCALAPPDATA", "")) / "Android/Sdk/platform-tools/adb.exe"
PHONE = "/storage/emulated/0/Android/data/io.github.sr3diaz.tvnitsmeter.v0capture/files"
APP = "io.github.sr3diaz.tvnitsmeter.v0capture/.CaptureActivity"
GOOD = {"# failures=0", "# orphans=0", "# stop=Finito"}


def adb(*args):
    return subprocess.run([str(ADB), *args], capture_output=True, check=True, text=True, encoding="utf-8").stdout


def last_folder():
    return (adb("shell", "ls", PHONE).split() or [""])[-1]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("seconds", type=int)
    ap.add_argument("--tempi", default="8.333,33.333,133.333", help="tempi di esposizione in ms")
    ap.add_argument("--camera", help="ID della fotocamera; senza, la sceglie l'app di cattura")
    ap.add_argument("--video", help="nome del video letto sullo schermo, non copiato dalla lista: finisce in video.txt (ADR 0048)")
    args = ap.parse_args(argv)
    if args.folder.exists():
        sys.exit(f"{args.folder} esiste già: sposta la cattura vecchia, non cancellarla")
    before = last_folder()
    adb("shell", "am", "start", "-S", "-n", APP, "--es", "times", args.tempi, "--ei", "seconds", str(args.seconds),
        *(["--es", "camera", args.camera] if args.camera else []))
    print(f"PLAY ORA. La cattura dura {args.seconds} secondi.", flush=True)
    time.sleep(args.seconds + 3)
    last = last_folder()
    if last == before:
        sys.exit("nessuna cattura nuova sul telefono")
    for _ in range(20):  # l'app scrive la riga "stop" per ultima
        if adb("shell", "tail", "-1", f"{PHONE}/{last}/frames.csv").startswith("# stop="):
            break
        time.sleep(1)
    args.folder.parent.mkdir(parents=True, exist_ok=True)
    adb("pull", f"{PHONE}/{last}", str(args.folder))
    if args.video:
        (args.folder / "video.txt").write_text(args.video + "\n", encoding="utf-8")
    end = (args.folder / "frames.csv").read_text(encoding="utf-8").splitlines()[-4:]
    good = set(end) >= GOOD
    print(f"{args.folder}: {'cattura copiata' if good else f'DA RIFARE {end}'}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
