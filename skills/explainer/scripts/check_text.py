#!/usr/bin/env python3
"""Check explainer text against the countable rules in references/writing.md.

Usage: check_text.py narration.txt | index.html

Errors (exit 1): a sentence over 25 words in a description (6.3) or over
20 words in an instruction (5.1), or a paragraph over 6 sentences (6.6).
Words are counted per rules 8.5 to 8.7: text in parentheses, quoted text,
formulas, numbers with units, and hyphenated words each count as one word,
and parenthetical text is checked as its own sentence.
Warnings: semicolons (8.1), Latin abbreviations (GR-6), passive voice with
a named agent (3.6), and contractions (4.2, page text only).
Always prints each paragraph's first sentence for the outline test (6.5).

HTML requires data-ste="desc" (25 words/sentence) or data-ste="proc"
(20 words/sentence). Classification is inherited by child blocks. Mark
non-prose labels data-ste="ui" and quoted source blocks data-ste="quote" to
exclude them explicitly. Exclusions are reported. Unmarked prose blocks are
checked provisionally as descriptions AND reported unclassified. Other
unmarked text is reported uncovered. Leftover template placeholders such as
[Topic] outside script, style, pre, and code are invalid structure (exit 2).

Plain text uses blank-line paragraphs and the 25-word description limit.

Exit codes: 0 = checked text passed (warnings/exclusions may remain);
1 = count violations with complete static coverage; 2 = incomplete coverage,
invalid classification/structure, or zero checked text (even with violations);
3 = usage/read error. All findings print regardless of exit precedence.

HTML parsing is static, not browser visibility analysis. CSS, generated text,
text-bearing attributes, external resources, SVG drawn by script and runtime
DOM changes require browser review. Never treat exit 0 as full rendered-page
coverage.
"""
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

MAX_WORDS, MAX_PROC_WORDS, MAX_SENTENCES = 25, 20, 6
UNITS = r"(?:%|°\s?[CF]?|mm|cm|km|m|kg|mg|g|ms|s|min|h|Hz|kHz|MHz|GHz|kW|W|V|A|KB|MB|GB|TB|px|ft|lb|psi|dB)\b"
LATIN = re.compile(r"\b(?:e\.g\.|i\.e\.|etc\.|viz\.|cf\.|et al\.)", re.I)
PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?"
                     r"(?:\w+ed|\w+en|\w+wn|built|made|held|sent|found|kept|set|put|done|led|told|paid|read)"
                     r"\s+by\b", re.I)
CONTRACTION = re.compile(r"\b\w+(?:n['’]t|['’](?:re|ve|ll|d|m))\b|\b(?:it|that|there|here|what|let)['’]s\b", re.I)
BLOCKS = {"p", "li", "dd", "dt", "td", "th", "figcaption", "blockquote", "caption", "summary"}
BOUNDARIES = BLOCKS | {
    "html", "body", "div", "section", "article", "main", "aside", "header",
    "footer", "nav", "ol", "ul", "table", "tr", "thead", "tbody", "tfoot",
    "h1", "h2", "h3", "h4", "h5", "h6", "button", "pre", "svg", "text", "figure",
}
SKIP = {"head", "script", "style", "noscript", "template", "title"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}
MODES = {"desc", "proc", "ui", "quote"}
PLACEHOLDER = re.compile(r"(?<!\\)\[[A-Za-z][^\]\n<>]{0,200}\]")
NON_PROSE = re.compile(r"<(script|style|pre|code)\b.*?</\1\s*>", re.S | re.I)


@dataclass
class TextBlock:
    text: str
    mode: str | None
    location: str
    provisional: bool = False
    excluded: str | None = None


@dataclass
class Frame:
    tag: str
    mode: str | None
    excluded: str | None
    boundary: bool


class VisibleText(HTMLParser):
    """Collect static text once, preserving inline adjacency and block breaks."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.blocks = []
        self.issues = []
        self.buf = []
        self.context = None

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        mode = parent.mode if parent else None
        excluded = parent.excluded if parent else None
        values = [value for key, value in attrs if key == "data-ste"]
        if values:
            if len(values) != 1 or values[0] not in MODES:
                self.issues.append(
                    f"line {self.getpos()[0]} <{tag}> invalid data-ste {values!r}"
                )
                mode = None
            else:
                mode = values[0]
            if tag not in BOUNDARIES and tag not in VOID and mode != (parent.mode if parent else None):
                self.issues.append(
                    f"line {self.getpos()[0]} <{tag}> classification changes on inline markup; "
                    "classify its containing block instead"
                )
        if tag in SKIP:
            excluded = excluded or f"non-rendered <{tag}>"
        if any(key == "hidden" for key, _ in attrs):
            excluded = excluded or "hidden attribute"
        boundary = tag in BOUNDARIES or bool(excluded)
        if boundary:
            self.flush()
        if tag == "br":
            self.handle_data(" ")
        if tag not in VOID:
            self.stack.append(Frame(tag, mode, excluded, boundary))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        match = next((i for i in range(len(self.stack) - 1, -1, -1)
                      if self.stack[i].tag == tag), None)
        if match is None:
            self.issues.append(f"line {self.getpos()[0]} unmatched </{tag}>")
            return
        if match != len(self.stack) - 1:
            self.issues.append(f"line {self.getpos()[0]} misnested </{tag}>")
        if any(frame.boundary for frame in self.stack[match:]):
            self.flush()
        del self.stack[match:]

    def handle_data(self, data):
        frame = self.stack[-1] if self.stack else Frame("document", None, None, False)
        location = next((f.tag for f in reversed(self.stack) if f.boundary), frame.tag)
        provisional = frame.mode is None and any(f.tag in BLOCKS for f in self.stack)
        context = (frame.mode, location, provisional, frame.excluded)
        if context != self.context:
            self.flush()
            self.context = context
        self.buf.append(data)

    def flush(self):
        text = " ".join("".join(self.buf).split())
        if text:
            mode, location, provisional, excluded = self.context
            self.blocks.append(TextBlock(text, mode, location, provisional, excluded))
        self.buf = []

    def finish(self):
        self.close()
        self.flush()
        if self.stack:
            self.issues.append("unclosed elements: " + ", ".join(f.tag for f in self.stack))


def mask(text):
    """Collapse one-word units. Return masked text and parenthetical sentences."""
    inner = []
    text = re.sub(r"\\\(.*?\\\)|\\\[.*?\\\]|\$\$.*?\$\$", " FORMULA ", text)
    text = re.sub(r"[“\"][^”\"]+[”\"]", " QUOTE ", text)

    def paren(m):
        inner.append(m.group(1))
        return " PAREN "
    text = re.sub(r"\(([^()]*)\)", paren, text)
    text = re.sub(r"\b\d[\d.,]*\s?" + UNITS, " NUM ", text)
    return text, inner


def sentences(paragraph):
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"(])", paragraph.strip()) if s.strip()]


def word_count(sentence):
    return len(sentence.split())


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args == ["--help"] or args == ["-h"]:
        print(__doc__)
        return 0
    if len(args) != 1:
        print("INPUT ERROR: expected one UTF-8 .txt or .html path", file=sys.stderr)
        return 3
    path = args[0]
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"INPUT ERROR: {exc}", file=sys.stderr)
        return 3
    html = path.lower().endswith((".html", ".htm"))
    issues = []
    if html:
        parser = VisibleText()
        parser.feed(raw)
        parser.finish()
        blocks, issues = parser.blocks, parser.issues
        for m in PLACEHOLDER.finditer(NON_PROSE.sub(" ", raw)):
            issues.append(f"template placeholder left in page: {m.group(0)}")
    else:
        blocks = [TextBlock(" ".join(p.split()), "desc", "plain text")
                  for p in re.split(r"\n\s*\n", raw) if p.strip()]

    excluded = [b for b in blocks if b.excluded or b.mode in {"ui", "quote"}]
    visible = [b for b in blocks if not b.excluded and b.mode not in {"ui", "quote"}]
    unclassified = [b for b in visible if b.mode is None]
    paragraphs = [b for b in visible if b.mode in {"desc", "proc"} or b.provisional]
    errors, warnings, outline = [], [], []
    for i, block in enumerate(paragraphs, 1):
        para = block.text
        max_words = MAX_PROC_WORDS if block.mode == "proc" else MAX_WORDS
        masked, inner = mask(para)
        sents = sentences(masked)
        orig = sentences(para)
        if orig:
            outline.append(f"{i:>3}. {orig[0]}")
        if len(sents) > MAX_SENTENCES:
            errors.append(f"paragraph {i}: {len(sents)} sentences (max {MAX_SENTENCES})")
        for s in sents + inner:
            n = word_count(s)
            if n > max_words:
                errors.append(f"paragraph {i}: {n} words (max {max_words}): {s.strip()[:90]}")
        if ";" in para:
            warnings.append(f"paragraph {i}: semicolon")
        for m in LATIN.findall(para):
            warnings.append(f"paragraph {i}: Latin abbreviation '{m}'")
        for m in PASSIVE.finditer(para):
            warnings.append(f"paragraph {i}: passive with a named agent '{m.group(0)}'")
        if html:
            for m in CONTRACTION.findall(para):
                warnings.append(f"paragraph {i}: contraction '{m}'")

    print(f"{len(paragraphs)} paragraphs checked in {path}")
    for e in errors:
        print("ERROR   ", e)
    for w in warnings:
        print("WARN    ", w)
    if html:
        print(f"COVERAGE: {len(unclassified)} unclassified/uncovered text blocks; "
              f"{len(excluded)} excluded text blocks")
        for b in unclassified:
            kind = "UNCLASSIFIED (provisional desc check)" if b.provisional else "UNCOVERED"
            print(f"{kind} <{b.location}>: {b.text[:120]}")
        for b in excluded:
            reason = b.excluded or f'data-ste="{b.mode}"'
            preview = "" if b.excluded else f": {b.text[:120]}"
            print(f"EXCLUDED <{b.location}> {reason}, {len(b.text)} characters{preview}")
        print("LIMIT: static HTML text only. CSS visibility/generated text, text-bearing "
              "attributes, external resources, script-drawn SVG and dynamic DOM text "
              "are not checked. Browser review is required; no full rendered-page coverage claim.")
    for issue in issues:
        print("INCOMPLETE", issue)
    if not paragraphs:
        print("INCOMPLETE: zero paragraphs checked")
    print("\nOutline (first sentence of each paragraph). It should tell the story alone:")
    print("\n".join(outline))
    incomplete = bool(unclassified or issues or not paragraphs)
    status = 2 if incomplete else 1 if errors else 0
    labels = {0: "CHECKED TEXT PASSED", 1: "COUNT VIOLATIONS", 2: "INCOMPLETE"}
    print(f"\nSTATUS {status}: {labels[status]}; {len(errors)} errors; {len(warnings)} warnings")
    return status


if __name__ == "__main__":
    sys.exit(main())
