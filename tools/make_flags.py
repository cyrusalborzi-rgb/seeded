"""Point 1 : fabrique assets/flags/<iso>.png (32×24) à partir des drapeaux SVG « flag-icons » (licence MIT).
Usage : npm pack flag-icons && tar xzf flag-icons-*.tgz ; python tools/make_flags.py package/flags/4x3
(Seulement à relancer si on ajoute des pays ; les PNG sont commités.)"""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import flags

src = Path(sys.argv[1]); out = flags.FLAG_DIR; out.mkdir(parents=True, exist_ok=True)
missing = []
for iso in flags.needed():
    svg = src / f"{iso}.svg"
    if not svg.exists():
        missing.append(iso); continue
    subprocess.run(["rsvg-convert", "-w", "32", "-h", "24", "-o", str(out / f"{iso}.png"), str(svg)], check=True)
print(len(list(out.glob("*.png"))), "drapeaux ;", "manquants :", missing)
