# Writing rules

Read before writing narration or page text. These methods paraphrase selected writing rules from the user-supplied ASD-STE100 Simplified Technical English, Issue 9 (2025-01-15), Part 1. Rule identifiers give traceability. The standard and its controlled dictionary are not bundled, so use plain, common words without enforcing the dictionary. Technical description mode applies the full standard instead. See `references/technical.md`.

## Sentences

- Write short, clear sentences with one topic each. No more than 25 words in a descriptive sentence. Rules 4.1 and 6.3.
- Keep articles and other small words. Do not compress a sentence into fragments. Avoid contractions in page text. Narration may use them. Rule 4.2, adapted.
- Link related sentences with connecting words such as "and", "but", "then", and "as a result". Rule 4.4.
- Put a condition the reader must know before the statement it governs. Rule 5.4, applied to descriptions too.

## Paragraphs

In narration, one paragraph is one scene.

- Give information gradually. Repeat key words and phrases so the structure stays visible. Rules 6.1 and 6.2.
- Give each paragraph one topic and no more than six sentences. Start with a topic sentence. Rules 6.4 to 6.6.
- Outline test. Read only the topic sentences. Together they must tell the story. Rule 6.5.

## Words

- Use one name for one thing, and keep wording consistent. Rules 1.11 and 9.4.
- Keep multi-word nouns to three words or fewer. Rule 2.1.
- Use the active voice. In a description, use the passive only when the actor is unknown or does not matter. Rule 3.6.
- Describe an action with a verb, not with a noun made from a verb. Rule 3.7.
- Do not use semicolons. Rule 8.1.
- Replace a pronoun with its noun when the pronoun could point at more than one thing. Rule GR-3.
- Do not use Latin abbreviations. Rule GR-6.

## Instructions

When the page tells the reader to do something, including button labels and the sentence that ends a section, write it as an instruction.

- No more than 20 words in an instruction sentence. Rule 5.1.
- One instruction per sentence unless the actions happen together. Rule 5.2.
- Start a command with the action verb. Rule 5.3.
- Put a necessary condition before the command. Rule 5.4.
- Use a note to explain, never to hide a required action. Rule 5.5.

## Example

Before. "Authorization failure results in the prevention of document retrieval."
After. "If access is denied, the system cannot retrieve the document."

The revision states the condition first and replaces action nouns with a verb.

## Skipped on purpose

- Part 2 dictionary (875 words). It bans common explainer words such as "explain," "however," and "should," and most of its examples come from aircraft maintenance.
- GR-7 ban on "he" and "she." Explainers about people need them. Use neutral terms for generic persons.
- 3.5 ban on "-ing" forms and 3.2 simple tenses only. Too stiff for narration.
- Section 7 (safety instructions) and the procedure rules in section 5 other than 5.1 to 5.5.

## Text classification

Mark visible HTML text with `data-ste`. A child inherits its parent's value. Override on the containing block where the purpose changes, never on inline markup. Close every element explicitly, because the checker flags unclosed or misnested elements.

- `desc` for descriptions, 25 words per sentence.
- `proc` for instructions and action buttons, 20 words per sentence.
- `ui` for short headings, counters, kickers, and other interface labels. Excluded from counting, reported for review.
- `quote` for exact quotations, source lists, and literal source text. Excluded from counting, reported for review.

Do not mark prose `ui` or `quote` to bypass a check. Technical description mode adds `note` and `safety`. See `references/technical.md`.

## Check

`scripts/check_text.py` enforces 6.3, 6.6, and 5.1 and flags 8.1, GR-6, 3.6, and 4.2. It prints the topic sentences for the outline test. Exit 0 passes the checked static text. Exit 1 means count violations. Exit 2 means uncovered text, an invalid `data-ste` value, a leftover bracketed placeholder, or zero checked text. Exit 3 is a usage or read error. It does not run scripts or resolve CSS, so review generated text in the browser. The remaining rules need your judgment. After editing the checker, run `python scripts/test_check_text.py`.
