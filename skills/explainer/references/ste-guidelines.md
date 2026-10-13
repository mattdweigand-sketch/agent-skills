# STE writing guidelines

Read before drafting in Technical description mode. The checker, `scripts/check_ste.py`, enforces the dictionary and the machine-checkable rules against `assets/ste-dictionary.json`. This page gets the first draft close, so the checker has less to catch. Rule numbers are from ASD-STE100 Issue 9 (2025-01-15). Where this page and the standard differ, the standard wins.

## The rules that shape a page

Words (section 1)

- 1.1 Use only words that are approved in the dictionary, technical nouns, or technical verbs.
- 1.2, 1.3 Use an approved word only as its listed part of speech and with its listed meaning. "Open" means to move from the closed position, not to go to a web page. "By" is a mathematical function word, so "sort by score" fails.
- 1.4, 3.1 Use only the listed forms of verbs and adjectives. The checker reads them from the dictionary.
- 1.5, 1.12 Any noun that fits one of the 22 technical-noun categories, and any verb that fits a technical-verb category, is allowed once you declare it. See "Technical terms" below.
- 1.7, 1.13 A technical noun stays a noun and a technical verb stays a verb. "The index" is fine. "Index the pages" needs a separate technical-verb entry.
- 1.10 No slang or jargon as technical nouns. The checker cannot judge this. You do, at the glossary.
- 1.14 American English spelling.

Noun groups and verbs (sections 2 and 3)

- 2.1 A multi-word noun has at most three words. "Content understanding module" is the limit.
- 3.2 Verb forms allowed: infinitive, imperative, simple present, simple past, past participle as an adjective, and future with "will". No "has been", "is being", "would".
- 3.4 No auxiliary verbs for complex constructions. "You can select" is fine. "You should select" is not.
- 3.5 No "-ing" verb forms, except inside a technical noun ("indexing operation").
- 3.6 Active voice. In descriptive text, passive only when the agent is unknown. "The file is deleted after seven days" fails. "Perplexity removes the file after seven days" passes.
- 3.7 Describe an action with a verb, not a noun. "Do a check of" becomes "check".

Sentences and paragraphs (sections 4 to 6)

- 4.2 No contractions and no dropped words. Keep "the", "a", "that".
- 4.5 Put an article or "this" or "these" before a noun.
- 5.1 Procedures: at most 20 words per sentence. 6.3 Descriptions: at most 25.
- 5.2, 5.3 One instruction per sentence, in the imperative. "Select Web." A condition goes first as its own statement. 5.4
- 5.5 A NOTE gives information only. Never an instruction.
- 6.1, 6.2 Give information gradually. Start each paragraph with its topic sentence. The checker prints these as an outline, and the outline must read as the page.
- 6.5, 6.6 One topic per paragraph, at most six sentences.

Safety and punctuation (sections 7 and 8)

- 7.1 to 7.3 WARNING for injury, CAUTION for damage or loss. Start with a command or condition, then say the risk.
- 8.1 All standard punctuation except the semicolon.
- 8.3 Parentheses only for references, item identifiers, or a quoted alternative name.
- 8.6 A number, a number with its unit, an abbreviation, an identifier, and a quoted string each count as one word.

## Technical terms

Declare each technical noun (TN) and technical verb (TV) in `PAGE/glossary.json` as `[term, "TN" or "TV", category, [other forms]]`. Categories are in `assets/ste-categories.json`. The ones a software page uses most:

| Category | Covers | Examples from a search page |
|---|---|---|
| TN 19 | Computer science, information and communication technology | model, index, passage, retrieval, reranker, latency, web page, file, thread |
| TN 15 | Documents, parts of documentation, standards | citation, sentence, paragraph, article, Help Center |
| TN 11 | Roles, people, organizations | administrator, user, organization, Perplexity |
| TN 9 | Numbers, units, time | billion, minute, ms, day |
| TN 7 | Mathematical and scientific terms | median, score |
| TN 21 | Law and regulations | trademark, personal data |
| TV 2a | Input and output processes | click, enter, press, type |
| TV 2b | User interface and application processes | delete, deselect, encrypt, filter, save, sort |
| TV 2c | System operations | download, upload, update, process, reboot |

Rules of thumb:

- Declare only terms the page uses. An unused glossary item is a warning.
- A declared term is matched as whole words, longest first, and case-insensitive. Add plural and other forms in the fourth field.
- Quoted text, `“like this”`, is exempt from the vocabulary check (TN 10). Use it for product strings such as “Choose sources”, for an exact phrase from a source, and for a term you quote rather than adopt.
- Digits pass. "450 billion" needs "billion" declared (TN 9). Write dates as 2025-09, because month names are not approved.
- Jargon adjectives have no category. Rewrite "agentic" or "multimodal" as a noun phrase or say what it does.
- Do not declare a noun that is already an approved word with another meaning. "Agent" is approved as a material (rule 1.3), so write "AI agent" as a two-word technical noun. For verbs the standard is looser: its own technical-verb examples include open, close, and install, which are also approved verbs. Declare such a verb as a TV only when the standard lists it, or when it names a computer process (rule 1.12). "Deploy" is on neither list, so write "put into operation".
- The seed glossary for AI and software pages is `assets/glossary-seed-ai.json`. Copy the entries you use into `PAGE/glossary.json`.

## Substitutions that come up most

From the dictionary. Alternatives are the approved words it names. "Alternatives" is shorthand for the dictionary's "use instead".

| Unapproved | Use instead |
|---|---|
| ensure, verify, take care | MAKE SURE |
| utilize | USE |
| perform, implement | DO |
| obtain, achieve | GET |
| provide | GIVE, SUPPLY |
| allow, enable | LET |
| require | NECESSARY (adj) |
| indicate | SHOW, IDENTIFY |
| display (v) | SHOW |
| proceed | CONTINUE |
| commence, initiate | START |
| terminate, end (v) | STOP, COMPLETE |
| modify | CHANGE |
| run (v) | OPERATE |
| get (v), in the sense of become | BECOME. GET is approved in the sense of obtain. |
| take (v) | REMOVE, READ, GET |
| should | MUST, or IF for a condition |
| may, would | CAN, or POSSIBLY |
| need (v) | NECESSARY (adj) |
| able | CAN |
| as (conj) | BECAUSE, WHILE |
| as to | ABOUT |
| due to | BECAUSE OF |
| prior to | BEFORE |
| via, by means of | THROUGH, WITH |
| within | IN |
| per | FOR EACH |
| up to | UNTIL, MAXIMUM |
| over (prep) | ABOVE, ON |
| under (prep) | BELOW, IN |
| next to | ADJACENT TO |
| close to | NEAR |
| including | WITH |
| however, yet | BUT |
| therefore | THUS |
| still (adv) | STAY, CONTINUE |
| already | IN PROGRESS |
| now | AT THIS TIME |
| often | FREQUENTLY |
| never | DO NOT |
| just (adv) | IMMEDIATELY, or delete it |
| several, a few | SOME |
| few | SMALL NUMBER, or give the number |
| enough | SUFFICIENT |
| additional | MORE |
| appropriate | APPLICABLE |
| whole | FULL, ALL |
| both | THE TWO |
| every | ALL, EACH |
| another | ONE MORE, DIFFERENT |
| big, great | LARGE |
| little | SMALL, SHORT |
| old | USED, EXPIRED |
| wrong | INCORRECT |
| true | CORRECT |
| following (adj) | THESE |
| later | SUBSEQUENT, THEN |
| next (adv) | THEN |
| last (v) | CONTINUE |
| way | PROCEDURE |
| kind | TYPE |
| order (n) | SEQUENCE |
| state (n), case (n) | CONDITION |
| place (n) | POSITION, AREA |
| job | TASK, WORK |
| help (n) | AID |
| people | PERSON, PERSONNEL |
| such as | FOR EXAMPLE |
| in case of | IF |
| so that | UNTIL, or rewrite with PREVENT |
| free from | NO |

Approved words that look unapproved, with their dictionary meaning: approximately, sufficient, thus, previously, examine, complete (v), display (n). Check the meaning before you use them.

## Patterns that cost the most time

- Ranking and ordering: "put the passages in a sequence by score" fails on "by". Write "give each passage a score and keep the passages with a high score".
- Navigation: "select a citation to open its source" fails on "open", whose approved meaning is to move from the closed position. Write "to go to its source", or declare "open" as a TV 2b, which the standard lists as a user-interface process.
- "Together" means in one group. For simultaneity write "at the same time".
- Month names and ordinals in dates fail. Write 2026-10-12.
- Units: "358 ms" needs "ms" declared, or write the value with the unit as one token the way the source does.
- Big numbers: digits pass, "billion" and "million" need TN 9.
- Two sources, two numbers: state both with dates. "The index has more than 450 billion web addresses.[5] In 2025-09, the index had more than 200 billion web addresses.[2]"
- The spaCy tagger sometimes calls a technical noun a verb at the start of a sentence. Put "the" before it, or review the warning in `PAGE/reviewed.json` with the reason.
