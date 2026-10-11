#!/usr/bin/env python3
"""Build the ASD-STE100 dictionary JSON from the user's copy of the standard.

Usage: build_ste_dictionary.py ASD-STE100.pdf ste-dictionary.json

Reads the Part 2 word list (pages footed "Page 2-1-...") with PyMuPDF and writes
one record per headword: word, pos, forms, meaning, ste, nonste, note, page,
approved. A headword in uppercase is approved. Tested on Issue 9 (2025-01-15),
which gives 2198 entries and 878 approved. Exits 1 when the parse looks wrong,
for example after a layout change in a new issue.
"""
import json
import re
import sys
from collections import defaultdict

import pymupdf

HEAD = re.compile(r"^(.+?)\s*\((n|v|adj|adv|pron|art|prep|conj)\)(.*)$")
FOOTER = re.compile(r"(?:Page )?2-1-[A-Z]\d*")


def column(x0, page_no):
    """Even pages are shifted 22 pt to the right of odd pages."""
    rel = x0 - (22 if page_no % 2 == 0 else 0)
    return 1 if rel < 140 else 2 if rel < 270 else 3 if rel < 400 else 4


def spans(doc):
    out = []
    for i, page in enumerate(doc):
        if not FOOTER.search(page.get_text()):
            continue
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for s in line["spans"]:
                    x0, y0 = s["bbox"][0], s["bbox"][1]
                    if s["text"].strip() and 85 <= y0 <= 715:
                        out.append((i, round(y0, 1), x0, column(x0, i), s["font"], s["text"]))
    return out


def first_word_page(all_spans):
    for i, y, x, col, font, text in all_spans:
        if col == 1 and "Bold" in font and text.strip().startswith("A (art)"):
            return i
    sys.exit("No 'A (art)' headword found. The word list layout changed.")


def entries(all_spans):
    start = first_word_page(all_spans)
    by_page = defaultdict(list)
    for s in all_spans:
        if s[0] >= start:
            by_page[s[0]].append(s)
    out = []
    for pg in sorted(by_page):
        rows = sorted(by_page[pg], key=lambda s: (s[1], s[2]))
        heads = []
        for s in (r for r in rows if r[3] == 1 and "Bold" in r[4]):
            if heads and s[1] - heads[-1][-1][1] <= 13.5:
                heads[-1].append(s)
            else:
                heads.append([s])
        for gi, g in enumerate(heads):
            y0 = g[0][1]
            y1 = heads[gi + 1][0][1] if gi + 1 < len(heads) else 999

            def text(col, bold=None):
                return " ".join(r[5].strip() for r in rows
                                if r[3] == col and y0 - 3 <= r[1] < y1 - 3
                                and (bold is None or ("Bold" in r[4]) == bold))

            head = " ".join(s[5].strip() for s in g)
            m = HEAD.match(head)
            word, pos, forms = (m.group(1).strip(), m.group(2), m.group(3).strip(" ,")) if m else (head, "phrase", "")
            out.append(dict(page=pg, head=head, word=word, pos=pos, forms=forms, meaning=text(2), ste=text(3),
                            nonste=text(4), note=text(1, bold=False), approved=word.upper() == word))
    return out


def main(pdf, dest):
    E = entries(spans(pymupdf.open(pdf)))
    n_ok = sum(e["approved"] for e in E)
    print(f"{len(E)} entries, {n_ok} approved")
    if len(E) < 1500 or n_ok < 600:
        sys.exit("Too few entries. Check the PDF and the column offsets in column().")
    json.dump(E, open(dest, "w"), indent=1)
    print(f"wrote {dest}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
