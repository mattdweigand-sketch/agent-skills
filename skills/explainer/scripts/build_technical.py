#!/usr/bin/env python3
"""Build a technical-description page from PAGE/src.html.

Usage: build_technical.py PAGE

Takes the theme CSS and the shared JavaScript helpers from templates/page.html,
so the web page mode stays the one owner of the theme. Fills three markers in
PAGE/src.html and writes PAGE/index.html:
  /*THEME*/      all CSS of templates/page.html
  /*HELPERS*/    the script of templates/page.html up to "// Demo 1"
  <!--GLOSSARY-->  one table row for each item in PAGE/glossary.json
It also sets the theme toggle label to "Change the color mode".
It also copies assets/fonts/ to PAGE/assets/fonts/. Exits 1 when a marker is
missing or a glossary item has an unknown category.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
RULE = {"TN": "1.5", "TV": "1.12"}
TOGGLE = "`Switch to ${t === 'dark' ? 'light' : 'dark'} mode`"


def theme_parts():
    page = (SKILL / "templates" / "page.html").read_text()
    css = re.search(r"<style>(.*?)</style>", page, re.S)
    js = re.search(r"<script>(.*?)// Demo 1", page, re.S)
    if not css or not js or "const ZONES =" not in js.group(1) or TOGGLE not in js.group(1):
        sys.exit("templates/page.html changed. Update theme_parts() in build_technical.py.")
    # Let each page name its own zones with ZONES = [...] before it draws.
    # Give the theme toggle a label that uses only STE words.
    return css.group(1), js.group(1).replace("const ZONES =", "let ZONES =", 1).replace(TOGGLE, "'Change the color mode'", 1)


def glossary_rows(page_dir):
    cats = json.load(open(SKILL / "assets" / "ste-categories.json"))
    rows = []
    items = json.load(open(page_dir / "glossary.json"))
    for term, kind, cat, _forms in sorted(items, key=lambda r: (r[1], r[0].lower())):
        name = cats.get(kind, {}).get(cat)
        if name is None:
            sys.exit(f"glossary.json: “{term}” has no {kind} category “{cat}”. See assets/ste-categories.json.")
        rows.append(f'<tr data-ste="quote"><td>{html.escape(term)}</td><td class="mono">{kind}</td>'
                    f'<td><span class="mono">{RULE[kind]} · {cat}</span> {html.escape(name)}</td></tr>')
    return rows


def main(page_dir):
    page_dir = Path(page_dir)
    src = (page_dir / "src.html").read_text()
    for marker in ("/*THEME*/", "/*HELPERS*/", "<!--GLOSSARY-->"):
        if src.count(marker) != 1:
            sys.exit(f"src.html must contain {marker} exactly once.")
    css, js = theme_parts()
    rows = glossary_rows(page_dir)
    out = src.replace("/*THEME*/", css).replace("/*HELPERS*/", js).replace("<!--GLOSSARY-->", "\n".join(rows))
    (page_dir / "index.html").write_text(out)
    shutil.copytree(SKILL / "assets" / "fonts", page_dir / "assets" / "fonts", dirs_exist_ok=True)
    print(f"wrote {page_dir / 'index.html'} with {len(rows)} glossary rows")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
