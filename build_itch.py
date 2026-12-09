#!/usr/bin/env python3
"""Package Nib's Island (world.html) as a self-contained HTML5 game for itch.io.

    python3 build_itch.py            # writes dist/itch/ and dist/nibs-island-itch.zip

The zip has index.html at its root, which is what itch.io's "HTML" game kind
expects. Nothing in it loads from the internet: three.js and the Alfa Slab One and
Work Sans fonts come from vendor/, with their licences in licenses/.
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor"

DESCRIPTION = (
    "Nib's Island: a small 3D party game starring a wooden toy pet. Race three "
    "rivals over an obstacle course on the water, or collect letters while giant "
    "letterpress blocks crash down in the letter storm. Win rounds to earn crowns."
)

FONT_FACES = "\n".join(
    "@font-face{font-family:'%s';font-style:normal;font-display:swap;"
    "font-weight:%d;src:url(fonts/%s) format('woff2')}" % face
    for face in [("Alfa Slab One", 400, "alfa-slab-one-400.woff2"),
                 ("Work Sans", 400, "work-sans-400.woff2"),
                 ("Work Sans", 600, "work-sans-600.woff2"),
                 ("Work Sans", 700, "work-sans-700.woff2")]
)

# Each pair must match world.html exactly once, so a change there that would
# leave the package loading from the web, or saying the wrong thing, fails here.
SWAPS = [
    ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
     '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Alfa+Slab+One&family=Work+Sans:wght@400;600;700&display=swap">\n',
     f"<style>\n{FONT_FACES}\n</style>\n"),
    ('<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>',
     '<script src="three.min.js"></script>'),
    # pet.py is not there for itch.io players, so do not tell them to run it.
    ('"sample pet · run pet.py world for yours"',
     '"sample pet · it grows as its owner types"'),
    ("The 3D engine could not load. Check your connection and reload the page.",
     "The 3D engine could not load. Try reloading the page, or another browser."),
]

FILES = {  # vendor file -> path in the package
    "three.min.js": "three.min.js",
    "alfa-slab-one-400.woff2": "fonts/alfa-slab-one-400.woff2",
    "work-sans-400.woff2": "fonts/work-sans-400.woff2",
    "work-sans-600.woff2": "fonts/work-sans-600.woff2",
    "work-sans-700.woff2": "fonts/work-sans-700.woff2",
    "three-LICENSE.txt": "licenses/three.js-MIT.txt",
    "alfa-slab-one-OFL.txt": "licenses/alfa-slab-one-OFL.txt",
    "work-sans-OFL.txt": "licenses/work-sans-OFL.txt",
}


def standalone_html(html: str) -> str:
    """world.html, rewritten to load nothing from the web."""
    start = html.index('<meta name="claude:search"')
    end = html.index(">", start) + 1
    html = html[:start] + f'<meta name="description" content="{DESCRIPTION}">' + html[end:]
    for old, new in SWAPS:
        count = html.count(old)
        if count != 1:
            raise SystemExit(f"build_itch: expected one {old[:60]!r} in world.html, found {count}")
        html = html.replace(old, new)
    return html


def build(out_dir: Path) -> Path:
    """Write the package to out_dir/itch and zip it; return the zip's path."""
    site = out_dir / "itch"
    if site.exists():
        shutil.rmtree(site)
    (site / "fonts").mkdir(parents=True)
    (site / "licenses").mkdir()
    html = standalone_html((ROOT / "world.html").read_text(encoding="utf-8"))
    (site / "index.html").write_text(html, encoding="utf-8")
    for src, dest in FILES.items():
        shutil.copyfile(VENDOR / src, site / dest)
    zip_path = out_dir / "nibs-island-itch.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(site.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(site).as_posix())
    return zip_path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    out.mkdir(parents=True, exist_ok=True)
    zip_path = build(out)
    print(f"Wrote {zip_path} ({zip_path.stat().st_size // 1024} KB)")
    print("Upload it to itch.io as an HTML game: https://itch.io/game/new")
