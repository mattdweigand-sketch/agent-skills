#!/usr/bin/env python3
"""Build the compact assets/ste-dictionary.json from a text extraction of ASD-STE100.

Usage: build_ste_dictionary_from_text.py TEXT.md assets/ste-dictionary.json

Sibling of build_ste_dictionary.py, which needs the PDF. Reads the Part 2
word-list pages (footer "Page 2-1-...") from a Markdown or plain-text
extraction. Parses all entries (Issue 9: 2198 entries, 878 approved; exits 1
when the counts drift far from that) and writes {"meta": {...}, "entries": [...]}
with the five fields check_ste.py reads: word, pos, forms, meaning, approved.

The output is compact on purpose. It keeps every approved entry in full,
because the checker needs the approved set to decide rule 1.1, and keeps every
unapproved entry as a substitution hint reduced to its approved alternatives
("utilize" -> "USE (v)"). Entries are arrays in the order given by "fields".
Only needed when a new Issue replaces the shipped file.
"""
import datetime
import json
import re
import sys
from pathlib import Path

HEAD = re.compile(r"^(.+?)\s*\((n|v|adj|adv|pron|art|prep|conj|con)\)(.*)$")
FOOTER = re.compile(r"Page 2-1-[A-Z]\d+")
SKIP = re.compile(r"^(Page 2-1-|Issue 9|2025-01-15|Word\b|\(part of speech\)|ASD-STE100|ASD STE100)")


def pages(text):
    out, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"^## PDF page (\d+)", line)
        if m:
            cur = {"no": int(m.group(1)), "lines": []}
            out.append(cur)
        elif cur is not None and not line.startswith("```"):
            cur["lines"].append(line)
    return [p for p in out if any(FOOTER.search(l) for l in p["lines"])]


def columns(lines):
    """Column starts from the header row. Falls back to the common layout."""
    for l in lines:
        if "ALTERNATIVES" in l and "STE EXAMPLE" in l:
            c2 = l.index("ALTERNATIVES")
            c3 = l.index("STE EXAMPLE")
            c4 = l.index("Non-STE") if "Non-STE" in l else c3 + 22
            return c2, c3, c4
    return 19, 46, 68


POS_TOKEN = re.compile(r"^(.*?\((?:n|v|adj|adv|pron|art|prep|conj|con)\),?)\s+(\S.*)$")
CAPS_THEN_LOWER = re.compile(r"^([A-Z][A-Z\-]+,?)\s+([A-Z]?[a-z].*)$")


def segments(line):
    """(start, text) for each run separated by two or more spaces.

    A headword that is only one space away from its meaning is split after
    its part-of-speech token, or after a leading uppercase word."""
    out = [(m.start(), m.group().strip()) for m in re.finditer(r"\S+(?: \S+)*", line)]
    if out and out[0][0] < 4:
        start, seg = out[0]
        m = POS_TOKEN.match(seg) or CAPS_THEN_LOWER.match(seg)
        if m:
            rest_start = start + seg.index(m.group(2), len(m.group(1)))
            out = [(start, m.group(1)), (rest_start, m.group(2))] + out[1:]
    return out


def col_of(start, c2, c3, c4):
    if start < c2 - 2:
        return 1
    if start < c3 - 5:
        return 2
    if start < c4 - 3:
        return 3
    return 4


def continues(last, c1, prev_c1):
    """Decide whether column-1 text c1 extends the headword text in last."""
    last_m = HEAD.match(last)
    if c1.startswith("("):
        return True
    if HEAD.match(c1) and last_m:
        return False
    if not last_m and prev_c1 is not None:
        return True  # a wrapped headword such as INTERCHANGE- / ABLE (adj)
    if last.rstrip().endswith(",") or last.count("(") > last.count(")"):
        return True
    if prev_c1 is not None and last_m and last_m.group(2) == "v":
        forms = [f for f in re.split(r"[,\s]+", last_m.group(3)) if f]
        return len(forms) < 3  # verb forms follow on the next lines
    return False


def entries(all_pages):
    out = []
    started = False
    for p in all_pages:
        c2, c3, c4 = columns(p["lines"])
        rows = []  # (col1_text or None, {2: [...], 3: [...], 4: [...]})
        for l in p["lines"]:
            if not l.strip() or SKIP.match(l.strip()) and l.startswith(("Page", "Issue", "2025", "Word", "(part", " ")) and not l[:1].isalpha():
                pass
            if not l.strip():
                rows.append((None, {}))
                continue
            if SKIP.match(l.strip()) and not l.startswith(" "):
                rows.append((None, {}))
                continue
            if "ALTERNATIVES" in l or "Approved meaning/" in l or "Simplified Technical English" in l:
                rows.append((None, {}))
                continue
            cols = {2: [], 3: [], 4: []}
            c1 = None
            for start, seg in segments(l):
                c = col_of(start, c2, c3, c4)
                if c == 1 and start < 4:
                    c1 = seg if c1 is None else c1 + " " + seg
                elif c == 1:
                    pass  # indented column-1 text is a note, not a headword
                else:
                    cols[c].append(seg)
            rows.append((c1, cols))
        # group head lines
        groups = []
        prev_c1 = None
        for i, (c1, cols) in enumerate(rows):
            if c1 is None:
                if groups and (groups[-1]["head"].rstrip().endswith(",") or
                               groups[-1]["head"].count("(") > groups[-1]["head"].count(")")):
                    continue  # a note row sits inside an unfinished headword
                prev_c1 = None
                continue
            if not started:
                if c1.startswith("A (art)"):
                    started = True
                else:
                    prev_c1 = None
                    continue
            last = groups[-1]["head"] if groups else ""
            cont = bool(groups) and continues(last, c1, prev_c1)
            if cont:
                groups[-1]["head"] += " " + c1
                groups[-1]["end"] = i
            else:
                groups.append({"head": c1, "start": i, "end": i})
            prev_c1 = c1
        for gi, g in enumerate(groups):
            y0 = g["start"]
            y1 = groups[gi + 1]["start"] if gi + 1 < len(groups) else len(rows)

            def text(col):
                return " ".join(" ".join(rows[k][1].get(col, [])) for k in range(y0, y1) if rows[k][1]).strip()

            head = re.sub(r"\s+", " ", g["head"]).strip()
            m = HEAD.match(head)
            if m:
                word, pos, forms = m.group(1).strip(), m.group(2), m.group(3).strip(" ,")
                pos = "conj" if pos == "con" else pos
                if "," not in forms and "(" not in forms and len(forms.split()) > 1:
                    forms = ", ".join(forms.split())  # PROTRUDES PROTRUDED PROTRUDED
            else:
                word, pos, forms = head, "phrase", ""
            meaning = re.sub(r"\s+", " ", text(2))
            out.append(dict(page=p["no"], head=head, word=word, pos=pos, forms=forms, meaning=meaning,
                            ste=text(3), nonste=text(4), note="", approved=word.upper() == word))
    return out


ALT = re.compile(r"((?:[A-Z][A-Z\-']+(?: [A-Z][A-Z\-']+)*) \((?:n|v|adj|adv|pron|art|prep|conj|TN|TV)\))")


def alternatives(meaning):
    """The approved alternatives named in an unapproved entry, e.g. 'USE (v)'."""
    found = ALT.findall(meaning)
    return ", ".join(dict.fromkeys(found)) or meaning[:60]


def main(src, dest):
    E = entries(pages(open(src, encoding="utf-8").read()))
    n_ok = sum(e["approved"] for e in E)
    print(f"parsed {len(E)} entries, {n_ok} approved")
    if not (2100 <= len(E) <= 2300) or not (850 <= n_ok <= 900):
        sys.exit("Entry count is far from the Issue 9 reference (2198 entries, 878 approved). Check the parser.")
    rows = [[e["word"], e["pos"], e["forms"], e["meaning"][:140], 1] for e in E if e["approved"]]
    rows += [[e["word"], e["pos"], "", alternatives(e["meaning"]), 0] for e in E if not e["approved"]]
    out = {"meta": {"standard": "ASD-STE100 Issue 9 (2025-01-15), Part 2 word list",
                    "built": datetime.date.today().isoformat(),
                    "built_from": f"text extraction {Path(src).name}, scripts/build_ste_dictionary_from_text.py",
                    "approved": n_ok, "substitution_hints": len(E) - n_ok,
                    "note": "Compact: approved entries in full, unapproved entries reduced to their approved alternatives. "
                            "No example columns, no page numbers.",
                    "use": "Personal use by the skill owner. ASD-STE100 is a trademark of ASD. Rebuild on a new Issue."},
           "fields": ["word", "pos", "forms", "meaning", "approved"],
           "entries": rows}
    json.dump(out, open(dest, "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"wrote {dest}: {n_ok} approved + {len(E) - n_ok} substitution hints")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
