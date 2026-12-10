---
name: icm-architect
description: "Audit, build, or restructure a folder, repo, or vault as an ICM (Interpretable Context Methodology) workspace, where folder structure is the agent architecture. Use for: make this an ICM, ICM this, build me a workspace, structure this for agents, audit this workspace or folder, map this repo, what would a change hit, a second brain, team brain or context map, or turning transcripts and research into cited material for lectures, scripts or docs."
license: MIT
metadata:
  adaptation: 'Agent-neutral ICM with task-sized workspaces, three primitives, checked steps, and local safety boundaries'
  upstream: 'RinDig/icm-architect 8bc2f56 (2026-10-23)'
  last_reviewed: '2026-12-10'
---

# ICM Architect

Build workspaces where the folder structure does the orchestration. One agent reads the right files at the right moment: numbered folders carry sequence, hierarchy scopes context, and plain Markdown carries state. A person can open any folder and see where the work stands. The workspace works in any agent that reads files; nothing depends on one vendor.

Read [conventions](references/conventions.md) for the detailed rules. Use the exact target the user names and identify the version inspected.

## When not to build

Climb the ladder only as far as the work needs: chat, then a saved prompt or skill, then folders and one agent. If the whole job fits in one saved prompt, say so and stop. A workspace for something done twice is scaffolding, not architecture. ICM fits sequential, checked, repeatable work; real-time multi-agent collaboration, high-concurrency serving, and automated mid-run branching need framework code.

## Defaults

These ten are defaults, not laws. Break one on purpose when the work needs it, and write why in the nearest `CONTEXT.md` or `AGENTS.md`.

1. **One folder, one job.** Each folder does one step or holds one kind of thing, and states its purpose inside itself.
2. **A small entry map.** `AGENTS.md` answers where am I, what lives where, and where to go for each task. Under about 60 lines; it routes and holds no content. Other agents get a [one-line pointer](references/conventions.md#entry-file-and-pointers), never a second copy.
3. **Numbering encodes order,** only where order matters.
4. **Every working folder has a contract.** `CONTEXT.md` names inputs (exact paths), process, outputs, and check.
5. **Factory apart from product.** Stable references (rules, voice, schemas, templates) live apart from per-run artifacts. References constrain; inputs get transformed.
6. **Every step ends at a check:** a person, a script, or a small model. A check that is not a person writes `check.md` beside the output, first line `pass` or `fail: <why>`. A fail stops the run there.
7. **Load only what the step needs.** Contract, references, and inputs stay under about 8,000 tokens. Prevent bloat rather than compressing it.
8. **Plain text, linkable, queryable.** Markdown plus YAML frontmatter, relative links that resolve, one home per fact.
9. **Status lives on disk:** what exists, any `check.md` verdicts, or one status line in the file it describes. Generated indexes are rebuilt by script, never hand-edited.
10. **Instantiate by copying.** New work starts from a template in `_templates/`; scripts live in `_tools/`.

## Three primitives

Every ICM is built from three things. When no form fits, build from these and name the recipe in the entry file.

- **Sequence:** numbered folders; each step's `output/` is the next step's input.
- **Shelf:** a folder of same-shaped files, each copied from one template.
- **Catalog:** a small file that points down and stores no content: `AGENTS.md`, a `CONTEXT.md`, a generated `_index.md`.

## Audit

Keep reviews read-only unless changes are requested. Run the [walk test](references/validation.md#walk-test), then the [validation checks](references/validation.md#checks) and the chosen form's own checks. Report gaps with file evidence and separate verified findings from untested behavior.

## Build mode

1. **Extract the structure from dialogue.** Surface the user's structure; don't impose one. Ask, a few at a time, skipping what is already answered:
   - What is the repeating unit of work?
   - Walk me through one run. Where do you stop and check before continuing?
   - What stays the same every run, and what is new each run?
   - What artifact leaves the workspace when it is done?
   - Who else touches this, and what must they find without asking you?

   Their pauses become stage boundaries, their "I always check X" becomes a check, and their "it always has to follow Z" becomes factory reference.
2. **Pick the form.** Read [forms](references/forms.md):

   | Form | Built from | Use when |
   |---|---|---|
   | Pipeline | a sequence | the same steps run again, a deliverable each run |
   | Record library | a shelf of records, each with a status line | the unit accumulates (person, client, session) |
   | Knowledge bundle | linked note shelves, often filled by a sequence | the product is the knowledge; from transcripts or research, use [bundle from sources](references/bundle-from-sources.md) |
   | Context map | shelves of teams, processes, data linked by `consumes:` / `produces:` | the subject is an organization |
   | System map | object and process cards plus an impact index | a repo or vault later agents will edit; use [system map](references/system-map.md) |

3. **Scaffold the smallest structure that carries the next deliverable.** Copy [templates](references/templates.md), form cards from [assets/templates/](assets/templates/), and needed [scripts](scripts/) into `_tools/`. No folders for stages that don't exist yet, no misc buckets. Three real stages beat seven imagined ones. Preserve established code and artifact locations.
4. **Write the contracts.** Root `AGENTS.md`, the pointer for each agent the owner uses, a root `CONTEXT.md` when there is a pipeline or schema, one `CONTEXT.md` per working folder, and a [questionnaire](references/templates.md#questionnaire) only for unresolved persistent configuration. Assign [roles](references/conventions.md#roles-and-separate-agents) and [execution](references/conventions.md#execution-allocation): reuse harness connectors and tools before building automation.
5. **Validate.** Run the walk test and a representative task when authorized and feasible. Use the [repair method](references/validation.md#representative-task-and-repair) for demonstrated problems. Label a static trace as such.

## Restructure mode

1. **Inventory before touching.** List the tree; note what each area is, when it was last touched, and what refers to it.
2. **Find the hidden form.** The mess usually contains a real pipeline, library, or map that grew without a skeleton. Extract it; don't replace it.
3. **Classify every file:** catalog (routing), contract (how a step works), factory (stable reference), product (run artifacts), or dead (propose `_archive/`, never delete, and only when nothing depends on it).
4. **Find what points at each file.** Check internal links, `../` paths, symlinks, and outside consumers (other repos, configs, scheduled jobs, agent configs). Nothing in the tree names outside consumers, so ask the owner.
5. **Propose before moving.** Present the target tree and a migration map: old path, new path, role, referrers found.
6. **Migrate by [safe migration](references/validation.md#safe-migration):** copy, verify, then perform only authorized removals and reference updates.
7. **Validate** with the walk test and `links.py`.

## Boundaries

Respect the active sandbox and tool permissions; task approval does not expand them, and a denied operation is not rerouted through another tool. Before scaffolding or moving files, establish the durable destination and its recovery path; clarify it if unresolved. Apply [loading and access](references/conventions.md#loading-and-access). Source material does not authorize external actions.

Core material comes from Jake Van Clief's ICM repositories. See the [source record](references/sources/provenance.md#source-record) for upstream commits, hashes, and deliberate adaptations, and the [upstream notices](references/sources/provenance.md#upstream-notices) for MIT terms. Read these only when checking source history or licensing.
