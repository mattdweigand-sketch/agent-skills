#!/usr/bin/env python3
"""Check a technical-description page against ASD-STE100 Issue 9.

Usage: check_ste.py PAGE/index.html [--dictionary ste-dictionary.json] [--concordance]

The dictionary defaults to assets/ste-dictionary.json in the skill folder.

Reads PAGE/glossary.json (declared technical nouns and verbs), the shared
reviewed warnings in assets/ste-reviewed.json, and PAGE/reviewed.json when it
exists. Build the dictionary with build_ste_dictionary.py.

Exits 1 on errors, which cannot be silenced, 2 on unreviewed warnings, and
3 on a usage error or a missing dictionary. A leftover bracketed template
placeholder such as [Title] outside script, style, pre, and code is an error.
A warning needs a decision. Fix the text, or add a reviewed entry with the
reason when the tagger is wrong. An entry matches only when its rule, message,
and context equal the printed warning, with the context copied from the » line.
An invalid data-ste value or #ste-strings type is an error. Exits 0 when the page is clean.
--concordance prints each approved word with its approved meaning (rule 1.3)
and each pronoun (GR-3) for manual review.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import spacy
from bs4 import BeautifulSoup, Comment, NavigableString, Tag

SKILL = Path(__file__).resolve().parent.parent
class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(3, f"usage error: {message}\n")


AP = Parser()
AP.add_argument("page")
AP.add_argument("--dictionary", default=str(SKILL / "assets" / "ste-dictionary.json"))
AP.add_argument("--concordance", action="store_true")
ARGS = AP.parse_args()
PAGE_DIR = Path(ARGS.page).resolve().parent
if not Path(ARGS.dictionary).exists():
    print(f"{ARGS.dictionary} not found. The skill ships assets/ste-dictionary.json. To rebuild it for a new Issue, "
          "run scripts/build_ste_dictionary.py (PDF) or scripts/build_ste_dictionary_from_text.py (text extraction).", file=sys.stderr)
    sys.exit(3)
ENTRIES = json.load(open(ARGS.dictionary))
if isinstance(ENTRIES, dict):  # compact form: {"meta", "fields", "entries": [[...], ...]}
    fields = ENTRIES.get("fields")
    ENTRIES = [dict(zip(fields, row)) if fields else row for row in ENTRIES["entries"]]
    for e in ENTRIES:
        e["approved"] = bool(e["approved"])
GLOSS = json.load(open(PAGE_DIR / "glossary.json"))
CATS = json.load(open(SKILL / "assets" / "ste-categories.json"))
NLP = spacy.load("en_core_web_sm")

POSMAP = {"n": "n", "v": "v", "adj": "adj", "adv": "adv", "prep": "prep", "conj": "conj", "pron": "pron", "art": "art"}

# ---------------------------------------------------------------- dictionary
approved = defaultdict(list)      # surface -> [(HEAD, pos, role)]
unapproved = defaultdict(list)    # surface -> [(head, pos, alternatives)]
meaning = {}
phrases = {}                      # "make sure" -> list of surfaces


def plural(w):
    if w.endswith("y") and w[-2:-1] not in "aeiou":
        return [w[:-1] + "ies"]
    if w.endswith(("s", "x", "z", "ch", "sh")):
        return [w + "es"]
    return [w + "s"]


for e in ENTRIES:
    head = e["word"].replace("- ", "").strip()
    low = head.lower()
    pos = e["pos"]
    if not e["approved"]:
        unapproved[low].append((head, pos, e["meaning"][:90]))
        continue
    meaning[(low, pos)] = e["meaning"][:140]
    forms = [f.strip(" ,()").lower() for f in re.split(r",|\s(?=\()|\(also", e["forms"]) if f.strip(" ,()")]
    forms = [f for f in forms if f and f != "no other verb forms."]
    if " " in low and "..." not in low:
        phrases[low] = (pos, [low] + forms)
        continue
    if pos == "n":
        approved[low].append((head, pos, "base"))
        for p in plural(low):
            approved[p].append((head, pos, "plural"))
    elif pos == "v":
        approved[low].append((head, pos, "base"))
        if low == "be":
            for f, r in [("is", "s"), ("are", "base"), ("was", "past"), ("were", "past")]:
                approved[f].append((head, pos, r))
        else:
            roles = ["s", "past", "pp"]
            if low in ("can",):
                roles = ["base", "past"]
            for f, r in zip(forms, roles):
                approved[f].append((head, pos, r))
    elif pos == "adj":
        approved[low].append((head, pos, "base"))
        for f in forms:
            approved[f].append((head, pos, "comparative"))
    else:
        approved[low].append((head, pos, "base"))

VERB_FORMS = defaultdict(dict)  # verb -> role -> surface
for s, lst in approved.items():
    for head, pos, role in lst:
        if pos == "v":
            VERB_FORMS[head.lower()].setdefault(role, set()).add(s)

APPROVED_ING = {"lighting", "opening", "routing", "servicing", "mating", "missing", "remaining", "something", "during"}

# ---------------------------------------------------------------- technical nouns and verbs
WORD = re.compile(r"[A-Za-z][A-Za-z0-9\-’']*|\d+(?:\.\d+)?[A-Za-z]*")


def tokens(s):
    return WORD.findall(s)


# Glossary keys use the same tokenizer as the text, so "GPT-6.1 Sol" or "Z.ai" match the way they are typed.
TN = {}
for term, kind, cat, forms in GLOSS:
    for f in [term] + forms:
        TN[tuple(tokens(f.lower()))] = (term, kind, cat)
TN_KEYS = sorted(TN, key=len, reverse=True)
PHRASE_KEYS = sorted((tuple(p.split()), p) for p in phrases)
PHRASE_SURF = {}
for p, (pos, surfs) in phrases.items():
    for s in surfs:
        PHRASE_SURF[tuple(s.split())] = p
PHRASE_KEYS = sorted(PHRASE_SURF, key=len, reverse=True)
UNITS = {"mm", "cm", "km", "m", "kg", "mg", "g", "ms", "s", "min", "h", "hz", "khz", "mhz", "ghz",
         "kw", "w", "v", "a", "kb", "mb", "gb", "tb", "px", "ft", "lb", "psi", "db"}  # mirrors UNITS in check_text.py
NUMWORDS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "zero", "first", "second", "third"}

LIMIT = {"desc": 25, "note": 25, "proc": 20, "safety": 20}
KINDS = {"desc", "proc", "note", "safety", "ui", "quote"}
PLACEHOLDER = re.compile(r"(?<!\\)\[[A-Za-z][^\]\n<>]{0,200}\]")
NON_PROSE = re.compile(r"<(script|style|pre|code)\b.*?</\1\s*>", re.S | re.I)

errors, warns = [], []
used = Counter()
tn_used = Counter()
topics = []
pron_lines = []
infos = []


REVIEWED = []
for f in (SKILL / "assets" / "ste-reviewed.json", PAGE_DIR / "reviewed.json"):
    if f.exists():
        REVIEWED += [(r["rule"], r["message"], r["context"], r["why"], f.name) for r in json.load(open(f))["reviewed"]]
matched = set()
reviewed = []


def err(rule, msg, ctx):
    errors.append(f"[{rule}] {msg}\n      » {ctx}")


def warn(rule, msg, ctx):
    for i, (r, m, c, why, src) in enumerate(REVIEWED):
        if r == rule and m == msg and c == ctx:
            matched.add(i)
            reviewed.append(f"[{rule}] {msg} — {why} ({src})")
            return
    warns.append(f"[{rule}] {msg}\n      » {ctx}")


# ---------------------------------------------------------------- text helpers
BLOCK = {"div", "p", "li", "button", "td", "th", "br", "h1", "h2", "h3", "summary", "caption", "figcaption", "ul", "ol", "tr"}


def text_of(el, own_type):
    """Text of el, with block separators, skipping refs, labels, and nested typed elements."""
    parts = []

    def walk(node):
        for ch in node.children:
            if isinstance(ch, Comment):
                continue
            if isinstance(ch, NavigableString):
                parts.append(str(ch))
            elif isinstance(ch, Tag):
                if ch.name in ("script", "style", "pre", "code", "svg"):
                    if ch.name == "code":
                        parts.append(" “CODE” ")
                    continue
                if ch.name == "sup" and "ref" in (ch.get("class") or []):
                    continue
                if ch.name == "b" and ch.get_text().strip() in ("NOTE:", "CAUTION:", "WARNING:"):
                    continue
                if ch.has_attr("data-ste") and ch is not el:
                    continue
                if ch.name in BLOCK:
                    parts.append(" ¶ ")
                walk(ch)
                if ch.name in BLOCK:
                    parts.append(" ¶ ")

    walk(el)
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def split_units(t):
    return [u.strip() for u in t.split("¶") if u.strip()]


def protect(t):
    """Replace quoted text and parentheses with one-word placeholders. Return text and inner parts."""
    quoted = re.findall(r"“[^”]*”", t)
    t = re.sub(r"“[^”]*?([.!?])”", r" Qtext\1 ", t)
    t = re.sub(r"“[^”]*”", " Qtext ", t)
    paren = []

    def rp(m):
        paren.append(m.group(1))
        return " Ptext "

    t = re.sub(r"\(([^()]*)\)", rp, t)
    return re.sub(r"\s+", " ", t).strip(), quoted, paren


def sentences(t):
    t = re.sub(r"(\d)\.(\d)", r"\1§\2", t)
    out = re.split(r"(?<=[.!?:])\s+(?=[A-Z“Q])|(?<=[.!?:])$", t)
    return [s.replace("§", ".").strip() for s in out if s and s.strip()]


def word_count(s):
    toks = tokens(s)
    n = 0
    i = 0
    while i < len(toks):
        if re.fullmatch(r"\d+(\.\d+)?", toks[i]) and i + 1 < len(toks) and toks[i + 1].lower() in UNITS:
            i += 2
            n += 1
            continue
        n += 1
        i += 1
    return n


def match_tn(toks, i):
    low = [t.lower() for t in toks]
    for k in TN_KEYS:
        if tuple(low[i:i + len(k)]) == k:
            return k
    return None


def match_phrase(toks, i):
    low = [t.lower() for t in toks]
    for k in PHRASE_KEYS:
        if tuple(low[i:i + len(k)]) == k:
            return k
    return None


def vocab(s, ctx):
    toks = tokens(s)
    i = 0
    tn_spans = []
    while i < len(toks):
        tok = toks[i]
        low = tok.lower()
        if tok in ("Qtext", "Ptext"):
            i += 1
            continue
        if re.fullmatch(r"\d+(\.\d+)?[A-Za-z]*", tok):
            i += 1
            continue
        k = match_tn(toks, i)
        if k:
            tn_used[TN[k][0]] += 1
            tn_spans.append((i, i + len(k), TN[k]))
            i += len(k)
            continue
        k = match_phrase(toks, i)
        if k:
            used[PHRASE_SURF[k]] += 1
            i += len(k)
            continue
        if low in NUMWORDS:
            i += 1
            continue
        if re.search(r"['’](t|re|ve|ll|d|m)$", low):
            err("4.2", f"contraction “{tok}”", ctx)
        base = re.sub(r"['’]s$", "", low)
        if base != low:
            warn("GR-8", f"possessive “{tok}”", ctx)
        if base in approved:
            used[base] += 1
        else:
            alt = unapproved.get(base)
            if alt:
                err("1.1", f"“{tok}” is not approved. Alternatives: " + " | ".join(f"({p}) {a}" for _, p, a in alt), ctx)
            else:
                err("1.1", f"“{tok}” is not in the dictionary and is not a declared TN/TV", ctx)
        if low.endswith("ing") and low not in APPROVED_ING and not k:
            err("3.5", f"-ing form “{tok}”", ctx)
        i += 1
    return toks, tn_spans


SP2STE = {"NOUN": {"n"}, "PROPN": {"n"}, "VERB": {"v"}, "AUX": {"v"}, "ADJ": {"adj"}, "ADV": {"adv"},
          "ADP": {"prep"}, "SCONJ": {"conj", "prep", "adv"}, "CCONJ": {"conj"}, "PRON": {"pron"},
          "DET": {"art", "adj", "pron"}, "PART": {"adv", "prep"}, "NUM": set()}


def tn_words(s):
    """Lowercase words that are inside a declared TN/TV in sentence s."""
    toks = tokens(s)
    out = {}
    i = 0
    while i < len(toks):
        k = match_tn(toks, i)
        if k:
            for j in range(i, i + len(k)):
                out[toks[j].lower()] = TN[k][1]
                for part in re.split(r"-", toks[j].lower()):
                    out[part] = TN[k][1]
            i += len(k)
        else:
            i += 1
    return out


def grammar(s, kind, ctx, first):
    tnw = tn_words(s)
    src = re.sub(r"\bthe Qtext\b", "the item", s).replace("Qtext", "the item").replace("Ptext", "items")
    if kind == "safety":
        src = src.lower().capitalize()
        src = re.sub(r"\b(mcp)\b", "MCP", src)
    doc = NLP(src)
    toks = [t for t in doc]
    for t in toks:
        low = t.lower_
        if t.is_punct or t.like_num:
            continue
        if low in tnw:
            kind_tn = tnw[low]
            if kind_tn == "TN" and t.pos_ == "VERB" and t.tag_ != "VBN":
                warn("1.7", f"technical noun “{t.text}” tagged as a verb", ctx)
            if kind_tn == "TV" and t.pos_ == "NOUN":
                warn("1.13", f"technical verb “{t.text}” tagged as a noun", ctx)
            continue
        # tense and form checks (rules 3.1 thru 3.5)
        if t.tag_ == "VBG" and low not in APPROVED_ING:
            err("3.5", f"-ing verb form “{t.text}”", ctx)
        if t.tag_ == "VBN" and t.pos_ in ("VERB", "AUX"):
            auxes = [c for c in t.children if c.dep_ in ("aux", "auxpass")]
            for a in auxes:
                if a.lemma_ == "have":
                    err("3.4", f"perfect tense “{a.text} {t.text}”", ctx)
            if any(c.dep_ == "auxpass" for c in t.children):
                agent = any(c.dep_ == "agent" for c in t.children)
                if agent:
                    err("3.6", f"passive with agent “{t.text}”", ctx)
                else:
                    infos.append(f"[3.3] be + past participle “{t.text}” (adjective of condition): {ctx}")
            ste_v = [h for h, p, r in approved.get(low, []) if p == "v"]
            if ste_v:
                forms = VERB_FORMS[ste_v[0].lower()]
                if low not in forms.get("pp", set()) and not any(p == "adj" for _, p, _ in approved.get(low, [])):
                    err("3.1", f"past participle “{t.text}” is not an approved form of {ste_v[0]}", ctx)
        if low == "could":
            err("CAN", "do not use COULD", ctx)
        if t.dep_ == "prt":
            pair = f"{t.head.lower_} {low}"
            if pair not in ("sign in", "signs in", "put on", "come on", "go off", "make sure"):
                warn("9.3", f"possible phrasal verb “{t.head.text} {t.text}”", ctx)
        # part of speech (rule 1.2)
        cands = approved.get(re.sub(r"['’]s$", "", low))
        if cands:
            ste_pos = {p for _, p, _ in cands}
            want = SP2STE.get(t.pos_, set())
            if t.tag_ == "PRP$":
                want = {"adj"}
            if t.dep_ == "amod" and t.tag_ in ("VBN", "VBG", "VBD"):
                want = {"adj"}
                pp = any(p == "v" and r == "pp" for _, p, r in cands)
                if pp:
                    want = {"adj", "v"}
            if low == "than":
                want = {"conj"}
            if want and not (ste_pos & want):
                warn("1.2", f"“{t.text}” tagged {t.pos_}; approved as {sorted(ste_pos)}", ctx)
        if low in ("it", "they", "them", "this", "these", "that", "which", "those") and t.pos_ in ("PRON", "DET"):
            pron_lines.append(f"{t.text!r}: {s}")
    # imperative checks
    root = [t for t in toks if t.dep_ == "ROOT"]
    imper = bool(root) and root[0].tag_ == "VB" and not any(c.dep_ in ("nsubj", "nsubjpass", "expl") for c in root[0].children)
    first_word = re.split(r"\W+", src.strip())[0].lower()
    m = re.match(r"^(?:If|When|In|Before|After|On|To|Until)\b[^,]*,\s*([A-Za-z]+)", src)
    lead = (m.group(1).lower() if m else first_word)
    if any(p == "v" and r == "base" for _, p, r in approved.get(lead, [])) or lead in ("sign", "enter", "open", "install", "download"):
        if not re.match(r"^(you|we|it|they)\b", src.strip(), re.I):
            imper = True if kind in ("proc", "safety") else imper
    if kind in ("desc", "note") and imper:
        err("6.0/5.5", "imperative form in descriptive text or note", ctx)
    if kind in ("proc", "safety") and first and not imper:
        warn("5.3", "first sentence of an instruction is not imperative", ctx)
    # multi-word nouns (rule 2.1)
    for ch in doc.noun_chunks:
        # rule 8.7: a hyphenated word counts as one word
        mods = [t for t in ch if t.pos_ in ("NOUN", "PROPN", "ADJ") and t.tag_ != "PRP$"
                and not (t.i > 0 and t.doc[t.i - 1].text == "-")]
        if len(mods) > 3:
            warn("2.1", f"long noun group “{ch.text}” ({len(mods)} words, a TN counts as its own words)", ctx)


def check_unit(u, kind, ctx_prefix=""):
    p_text, quoted, paren = protect(u)
    if ";" in u:
        err("8.1", "semicolon", u)
    for lat in ("e.g.", "i.e.", "etc.", " vs.", " via "):
        if lat in u:
            err("GR-6", f"Latin abbreviation “{lat.strip()}”", u)
    sents = sentences(p_text)
    if kind in LIMIT:
        if kind == "desc" and len(sents) > 6:
            err("6.6", f"{len(sents)} sentences in one paragraph", u)
    for idx, s in enumerate(sents):
        ctx = (ctx_prefix + s)[:220]
        vocab(s, ctx)
        if kind in LIMIT:
            n = word_count(s)
            if n > LIMIT[kind]:
                err("5.1/6.3", f"{n} words (maximum {LIMIT[kind]} for {kind})", ctx)
            grammar(s, kind, ctx, idx == 0)
        if kind == "safety" and s.upper() != s:
            warn("7", "safety text is not in uppercase", ctx)
    for inner in paren:
        check_unit(inner, "desc" if kind != "ui" else "ui", "(in parentheses) ")
    return sents


# ---------------------------------------------------------------- main
def main(path, show_conc):
    for term, kind, cat, _forms in GLOSS:
        if cat not in CATS.get(kind, {}):
            err("1.5/1.12", f"glossary item “{term}” has no {kind} category “{cat}”", "glossary.json")
    raw = open(path).read()
    for m in PLACEHOLDER.finditer(NON_PROSE.sub(" ", raw)):
        err("PLACEHOLDER", f"template placeholder left in page: {m.group(0)}", path)
    soup = BeautifulSoup(raw, "lxml")
    body = soup.body
    # coverage: every visible string has a typed ancestor
    for s in body.find_all(string=True):
        if not s.strip() or isinstance(s, Comment) or s.parent.name in ("script", "style"):
            continue
        if s.find_parent(attrs={"data-ste": True}) is None:
            err("COVER", f"text is not in a typed element: {s.strip()[:60]!r}", s.parent.name)
    typed = body.find_all(attrs={"data-ste": True})
    for el in typed:
        kind = el["data-ste"]
        if kind not in KINDS:
            err("TYPE", f"invalid data-ste value {kind!r}; use one of {sorted(KINDS)}", text_of(el, kind).strip()[:120])
            continue
        if kind == "quote":
            continue
        t = text_of(el, kind)
        units = split_units(t)
        for u in units:
            sents = check_unit(u, kind)
            if kind == "desc" and el.name == "p" and sents:
                topics.append(sents[0])
    # attributes
    for el in body.find_all(attrs={"aria-label": True}):
        check_unit(el["aria-label"], "ui", "aria-label: ")
    check_unit(soup.title.get_text(), "ui", "title: ")
    md = soup.find("meta", attrs={"name": "description"})
    if md:
        check_unit(md["content"], "desc", "meta: ")
    # strings used by the script
    node = soup.find("script", id="ste-strings")
    js = json.loads(node.get_text()) if node else {}
    for key, v in js.items():
        if v.get("type") not in KINDS:
            err("TYPE", f"invalid type {v.get('type')!r} in #ste-strings; use one of {sorted(KINDS)}", f"js:{key}: {v.get('text', '')}"[:120])
            continue
        check_unit(v["text"], v["type"], f"js:{key}: ")
    # vertical lists (rule 4.3)
    for ul in body.find_all(["ul", "ol"]):
        if ul.get("class") and "refs" in ul["class"]:
            continue
        items = [li for li in ul.find_all("li", recursive=False)]
        texts = [protect(text_of(li, "x").replace("¶", " "))[0].strip() for li in items]
        if not texts:
            continue
        prev = ul.find_previous_sibling()
        if ul.get("data-ste-list") and prev is not None and not text_of(prev, "x").rstrip().endswith(":"):
            err("4.3", "text before a vertical list does not end with a colon", text_of(prev, "x")[:80])
        for i, tx in enumerate(texts):
            if tx and not (tx[0].isupper() or tx[0].isdigit() or tx.startswith("Qtext")):
                err("4.3", "list item does not start with an uppercase letter", tx[:80])
            if tx.endswith((",", ";")):
                err("4.3", "list item ends with a comma or semicolon", tx[:80])
        if ul.get("data-ste-list") and not texts[-1].endswith("."):
            err("4.3", "last list item does not end with a period", texts[-1][:80])

    for i, (r, m, c, why, src) in enumerate(REVIEWED):
        if src == "reviewed.json" and i not in matched:
            warns.append(f"[reviewed] entry matches no warning. Remove it from reviewed.json\n      » {m} / {c}")
    for term, *_ in GLOSS:
        if term not in tn_used:
            warn("1.5", f"glossary item “{term}” is not used. Remove it from glossary.json", "glossary.json")
    print("=" * 70)
    print(f"ERRORS: {len(errors)}")
    for e in errors:
        print("  " + e)
    print(f"\nWARNINGS: {len(warns)}")
    for w in sorted(set(warns)):
        print("  " + w)
    print(f"\nREVIEWED WARNINGS: {len(set(reviewed))}")
    for r in sorted(set(reviewed)):
        print("  " + r)
    print(f"\nINFO: {len(infos)}")
    for i in sorted(set(infos)):
        print("  " + i)
    print("\nTOPIC SENTENCES (rule 6.5 outline test):")
    for t in topics:
        print("  - " + t)
    print(f"\nTN/TV used: {len(tn_used)} of {len(GLOSS)} declared.")
    if show_conc:
        print("\nAPPROVED WORDS USED (rule 1.3 meaning review):")
        for w, c in sorted(used.items()):
            ms = [f"({p}) {m}" for (lw, p), m in meaning.items() if lw == w]
            if not ms:
                ms = [f"{h}({p})/{r}" for h, p, r in approved.get(w, [])]
            print(f"  {w} ×{c}: " + " | ".join(ms)[:200])
        print("\nPRONOUNS (GR-3 review):")
        for p in pron_lines:
            print("  " + p[:200])
    return 1 if errors else 2 if warns else 0


if __name__ == "__main__":
    sys.exit(main(ARGS.page, ARGS.concordance))
