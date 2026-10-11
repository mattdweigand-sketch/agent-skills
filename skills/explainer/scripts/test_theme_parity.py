#!/usr/bin/env python3
"""Check that templates/page.html and templates/explainer_scene.py share one dark palette.

Run with python scripts/test_theme_parity.py after editing either file.
Compares the hex tokens in the page's dark :root block with the constants in
the scene module. LINE and LINE_STRONG are translucent in CSS, so the test
composites them over the page background before comparing.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "templates" / "page.html"
SCENE = ROOT / "templates" / "explainer_scene.py"

# scene constant -> CSS custom property
TOKENS = {
    "BG": "--bg", "PANEL": "--panel", "SURFACE": "--surface",
    "TEXT": "--text", "TEXT_2": "--text-2", "MUTED": "--muted",
    "PRIMARY": "--primary", "SECONDARY": "--secondary",
    "FOCUS": "--focus", "CONTRAST": "--contrast",
}
COMPOSITED = {"LINE": "--line", "LINE_STRONG": "--line-strong"}


def css_dark_block(page_text):
    match = re.search(r":root\s*\{(.*?)\}", page_text, re.S)
    if not match:
        raise AssertionError("page.html has no :root block")
    return match.group(1)


def css_value(block, prop):
    match = re.search(re.escape(prop) + r"\s*:\s*([^;]+);", block)
    if not match:
        raise AssertionError(f"page.html :root has no {prop}")
    return match.group(1).strip()


def scene_value(scene_text, name):
    match = re.search(r"^" + name + r"\s*=\s*\"(#[0-9A-Fa-f]{6})\"", scene_text, re.M)
    if not match:
        raise AssertionError(f"explainer_scene.py has no {name} constant")
    return match.group(1).upper()


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def composite(css_rgba, bg_hex):
    match = re.fullmatch(r"rgb\((\d+)\s+(\d+)\s+(\d+)\s*/\s*([.\d]+)\)", css_rgba)
    if not match:
        raise AssertionError(f"unexpected translucent value {css_rgba!r}")
    fg = tuple(int(match.group(i)) for i in (1, 2, 3))
    alpha = float(match.group(4))
    bg = hex_rgb(bg_hex)
    out = tuple(round(b + (f - b) * alpha) for f, b in zip(fg, bg))
    return "#%02X%02X%02X" % out


class ThemeParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = css_dark_block(PAGE.read_text(encoding="utf-8"))
        cls.scene = SCENE.read_text(encoding="utf-8")

    def test_solid_tokens_match(self):
        for name, prop in TOKENS.items():
            with self.subTest(token=name):
                self.assertEqual(css_value(self.block, prop).upper(), scene_value(self.scene, name))

    def test_translucent_lines_match_when_composited(self):
        bg = css_value(self.block, "--bg")
        for name, prop in COMPOSITED.items():
            with self.subTest(token=name):
                self.assertEqual(composite(css_value(self.block, prop), bg), scene_value(self.scene, name))


if __name__ == "__main__":
    sys.exit(unittest.main())
