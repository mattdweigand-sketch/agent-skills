"""Install the bundled PPLX fonts for Manim. Converts assets/fonts/*.woff2 to TTF in ~/.local/share/fonts.

Usage: python scripts/install_fonts.py
Needs: pip install fonttools brotli
"""
import subprocess
import sys
from pathlib import Path

try:
    from fontTools.ttLib import TTFont
except ImportError:
    sys.exit("Missing fontTools. Run: pip install fonttools brotli")

SRC = Path(__file__).resolve().parent.parent / "assets" / "fonts"
DST = Path.home() / ".local" / "share" / "fonts"
DST.mkdir(parents=True, exist_ok=True)

fonts = sorted(SRC.glob("*.woff2"))
if not fonts:
    sys.exit(f"No .woff2 files in {SRC}")
for woff in fonts:
    font = TTFont(woff)  # needs brotli for woff2
    font.flavor = None
    out = DST / (woff.stem + ".ttf")
    font.save(out)
    print(f"{font['name'].getBestFamilyName()}  ->  {out}")

subprocess.run(["fc-cache", "-f", str(DST)], check=True)
listed = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
missing = [f for f in ("PPLX Serif", "PPLX Sans") if f not in listed]
if missing:
    sys.exit(f"Fonts not visible to fontconfig: {', '.join(missing)}")
print("OK. PPLX Serif and PPLX Sans are installed.")
