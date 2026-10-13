# Technical description mode

Read when the hub routes to Technical description. Build one reference page, a Description and Operation document, written in ASD-STE100 Issue 9 with its dictionary. It uses the web page theme. Use the website-building skill only for technical implementation, its browser-testing workflow, and delivery. `references/writing.md` and `scripts/check_text.py` do not apply in this mode, because the full standard replaces them.

## Setup

1. Run `bash scripts/setup_env.sh technical`. It installs or confirms the Python packages, the spaCy model, and the bundled dictionary, and prints a pass or fail line for each.
2. The dictionary ships with the skill at `assets/ste-dictionary.json`. It is the Issue 9 word list in compact form: all 878 approved entries with their forms and meanings, and the 1320 unapproved entries reduced to their approved alternatives. No example columns, no page text, about 120 KB. Its `meta` block records the source and build date. Nothing needs to be uploaded. When a new Issue replaces Issue 9, rebuild it from a text extraction with `python scripts/build_ste_dictionary_from_text.py TEXT assets/ste-dictionary.json`. It writes the compact form and exits 1 when the entry counts drift far from the Issue 9 reference (2198 entries, 878 approved). The PDF route, `pip install pymupdf` then `python scripts/build_ste_dictionary.py PDF assets/ste-dictionary.json`, writes the full list form with no `meta` block, which the checker also reads. Paths that start with `scripts/`, `templates/`, or `assets/` are in the skill folder.
3. Read `references/ste-guidelines.md` before drafting. It holds the rules that shape a page, the substitutions that come up most, and the technical-term pattern. Copy the AI and software terms you use from `assets/glossary-seed-ai.json` into `PAGE/glossary.json`.

## Facts

- Research before you write. Put a numbered reference, `<sup class="ref"><a href="#rN">[N]</a></sup>`, on every sentence that states a sourced fact. In the list, write `Title. Publisher, Date.` with the title linked. Mark a source with no URL as `Internal document.`
- Keep each claim tied to its source in the text, for example "The documentation writes that..." or "In the tests from the Slack thread...". When two sources disagree, state both.
- Say when a value is calculated, and say what you calculated it from.
- Label example data in a NOTE under the figure and again in the footer.

## Page shape

- Start from `templates/technical.html`. Keep its top bar, hero, footer statement, and the fixed text of the Technical nouns and technical verbs section. The template leaves out Necessary information. The glossary table has no number, so the fixed text stays correct after you renumber. The hero has the kicker `Description and Operation · Issue 1 · DATE`, the item name as the title, a lead of two or three sentences, and three fact tiles.
- Use these sections in this order. Delete a section that does not apply, then renumber.
  1. General. The scope, the question that started the document, and definitions in quotes.
  2. Primary parts, or a comparison. One table.
  3. Operation. A numbered sequence after a lead-in that ends with a colon, then the run figure.
  4. Procedure. Title it as a noun phrase, such as `Approval of a transfer`. Put a CAUTION or WARNING before the step it applies to and a NOTE after it. Add a code block when the procedure calls an API.
  5. Configurations, limits, or cost. A picker figure or a table.
  6. Necessary information. Open items, only when there are some.
  7. Technical nouns and technical verbs.
  8. References.
- Use two or three figures. Draw each one with the shared frame helpers. Read the sections `The frame`, `Objects`, and `Controls` in `references/web.md` and follow them. Set `ZONES` once at the top of the page script. The counter can show a value with its unit, such as `$0.10`, when the figure is about a quantity.
- Name figures `Figure N · Title` and tables `Table N · Title`.
- Use only theme tokens. The template CSS already has tables, cards, step lists, NOTE, CAUTION, WARNING, the glossary, and references.

## Language

The checker owns the countable rules. Do these by hand.

- Mark every visible text element with `data-ste`. Use `desc` for descriptions, `proc` for instructions and buttons that give a command, `note` for text that starts with `<b>NOTE:</b>`, `safety` for CAUTION and WARNING text in uppercase, `ui` for headings, labels, and picker options, and `quote` for references and code. The first two and last two values match `references/writing.md`. Put every string that JavaScript shows in `#ste-strings` with its type.
- Declare each technical noun and technical verb in `PAGE/glossary.json` as `[term, "TN" or "TV", category, [other forms]]`. Category keys are in `assets/ste-categories.json`. Keep the fixed-text items from `templates/glossary.json`.
- Put code names in `<code>`. The checker reads them as quoted text. In `#ste-strings`, write them in curly quotes and turn them into `<code>` in the script.
- Use an approved word only in its approved meaning. For example, OPEN means "that lets something go in or out", not "not resolved".
- The checker prints alternatives for unapproved dictionary words. For words outside the dictionary, and for meanings it cannot see, use the substitutions and patterns in `references/ste-guidelines.md`.
- If a warning is a tagger error, try a clearer sentence first. If the sentence is already the clearest one, add an entry to `PAGE/reviewed.json`. Use the format of `assets/ste-reviewed.json`, `{"reviewed": [{"rule": ..., "message": ..., "context": ..., "why": ...}]}`. Reviewed entries silence warnings only. They never silence errors.

## Build and check

1. Copy `templates/technical.html` to `PAGE/src.html` and `templates/glossary.json` to `PAGE/glossary.json`.
2. Write the content and the glossary. Replace every bracketed placeholder.
3. Run `python scripts/build_technical.py PAGE`. It adds the theme and the helpers from `templates/page.html`, fills in the glossary table, and copies the fonts.
4. Run `python scripts/check_ste.py PAGE/index.html`. It reads the bundled dictionary. Repeat steps 2 to 4 until it exits 0. Exit 1 means errors, including a leftover bracketed placeholder or an invalid `data-ste` value, 2 means warnings that are not reviewed, and 3 means a usage error or a missing dictionary. To review a warning, copy its » line into `PAGE/reviewed.json` as the context, with the rule, the message, and the reason.
5. Read the printed topic sentences. They must make an outline of the page.
6. Run it again with `--concordance`. Compare each approved word with its printed meaning, and check each pronoun for ambiguity. Fix mismatches.
7. Serve the page with `python -m http.server` so the fonts load. Then run the checks in the `Check` section of `references/web.md`, except `check_text.py`.

Done when steps 4 to 7 pass.

## Deliver

- Report the number of reviewed warnings and every entry in `PAGE/reviewed.json`.
