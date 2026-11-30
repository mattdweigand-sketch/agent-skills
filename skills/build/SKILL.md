---
name: build
description: "Four-gate build workflow: memo, fast proof of concept, test-table hardening, ship. Use only for /build or when the user asks for the build workflow on a new tool, automation, skill, or document. Not for websites, edits to existing work, bug fixes, or review-only requests."
---

# Build

Four gates in order. Do not start a gate until the previous one passes. A plan-only or review-only request stays read-only.

## 1. Memo

Read the conversation and existing work first. Ask only for what is missing, one question at a time, with a recommended answer. Cover:

1. What it is.
2. Who it is for. Name a real person.
3. What it is not. This is the scope limit.
4. What done looks like, in observable terms.
5. The smallest version that proves it is possible.
6. The features or contents it needs.

Write the memo to a file in the working folder. Do not build until all six are answered. Turn "simple", "reliable", or "good" into an example or limit.

## 2. Proof of concept

Answers "can this be done". Not "is it ready".

1. Cut list. State what will not be built, what existing tools replace, and whether it needs building at all. If it does not, stop and say so.
2. Time cap. Estimate the time, cut it by 75 percent, and build to that.
3. Build only the smallest version from the memo. Keep one point of view. Park every "more features" idea in a list instead of building it.
4. Run it on one real example from the interview. Show the user the result and the parked list. If the user is present or the result is external-facing, wait for a go before hardening. Otherwise continue.

## 3. Harden

A proof of concept that worked once is not done.

1. Cut scope first.
2. Write a table of 5 to 10 rows from the memo's "what done looks like". Columns: behavior, test, launch-blocking bar, good-enough bar.
3. Run every row against the real result. Report pass or fail with the evidence. A completion claim or a success message is not evidence.
4. Fix failures and rerun. If a component fails more than about 20 percent of the time and cannot be fixed, remove it unless the user keeps it.
5. Stop when every row clears its launch-blocking bar. Do not chase perfect.

Scale rigor to the cost of an error. A one-off artifact gets 2 or 3 rows. Anything unattended gets the full table. The 75 percent and 20 percent figures are the video creator's heuristics, not Wang's. State them as defaults.

Tell mechanical checks from judgment and name what only the user can judge.

## 4. Ship

Lead with the artifact. State what was checked, what failed and was cut, and any open user decision. Link the memo and test table. Invoking `/build` does not authorize sending, publishing, deploying, or widening scope.

## Rules

- Keep existing approval gates in the owning workspace.
- If a required check cannot run, say what remains unverified.
- Do not weaken a bar to pass it.

---

Owner: Matt Weigand. Last reviewed: 2026-11-30. Source: Austin Marchese, "Stop Building Claude Projects Nobody Wants. Copy Alexandr Wang Instead", https://youtu.be/ZAe1nZKChfE, published 2026-11-17.
