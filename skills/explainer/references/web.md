# Web page mode

Read when the hub routes to the web page. Use the website-building skill only for technical implementation, its browser-testing workflow, and delivery. This file and `templates/page.html` own the look, layout, teaching structure, and checks.

## Page shape

- Build a very simple single-scrolling page with the finish of a dark keynote. Keep it calm, sparse, and precise. If a reader cannot tell what a figure asks of them within a few seconds, simplify it.
- Start from `templates/page.html`. Keep its tokens, fonts, top bar, theme toggle, figure panel, controls, readout styles, and shared frame helpers. Replace its two demo figures. PPLX Serif in light weight sets the title, headings, figure counters, and recap. PPLX Sans sets reading text, tiles, controls, and captions. PPLX Mono sets small uppercase labels. Dark is the default and the toggle switches to the light variant. Do not add new colors.
- Hero. A mono kicker, a title that states a claim on two lines, a hairline rule, and a lead of two short sentences. No figure in the hero.
- Sections. Use 4 or 5 numbered sections in the hub order. Label each by its beat, as `01 · The question`, `02 · One example`, `03 · The mechanism`, `04 · The rule`, plus at most one topic section such as `05 · Where it runs`. Write each heading as a short claim that ends with a period.
- Figures. Use 3 or 4. A section may reuse the figure before it instead of adding one. Its prose then tells the reader to run that figure again with the other choice.
- Recap. Two short lines split with `<br>`.
- Keep reading text to about 680 px wide and figures up to about 1000 px. Put the control between the figure and its caption, and make the caption the live readout.

## The frame

- Draw every figure inside the same frame, built by `frame()` and `drawFrame()`. It has a big serif counter at the top left, a mono label under it that names what the counter counts, a narrow side zone, and a wide dashed main zone. On narrow screens the side zone stacks on top.
- Name the two zones for the places or stages that the topic's objects live in. Examples are Cloud and Your boundary, Before and After, Outside and Inside, Request and Response, or Today and Next year. Set them once in `ZONES` and keep them on every figure. Use the main zone for the place or stage the page is about.
- Show the counter as `N of M` and name the unit in the label, such as `SOURCES THE MODEL CAN READ`. Every control changes the counter. Start a prediction figure at `? of M`.
- When the topic has more than two places or stages, show the extra ones as tiles or rows inside the main zone. Do not add a third zone.

## Objects

- Use tiles from `block()` for the things the topic is about. A tile is a large rounded rectangle with its name at the bottom left and an optional mono sub-label. `block()` wraps a long name by measured width and logs a console error when the name or sub-label cannot fit the tile, which fails the zero-console-errors check. Size tiles for the longest name at 375 px, or shorten the name. Show state with `set()`. `off` is neutral, `on` is solid primary for the active state, `alt` is the secondary tint for a supporting or outside object, and `focus` is a primary outline.
- Use chips from `chip()` only for things that travel, and move them with `glide()`. `c-sec` is the default, `c-focus` marks the thing to watch, and `c-con` marks flagged or wrong items.
- Use `doc()` for an output that fills in line by line while the work runs.
- Turn the main zone `hot` only while a figure waits for the reader's decision.
- Default to tiles and chips. Do not draw node graphs, curved arrows, halos, or glows. Draw a plot or a geometric diagram only when the idea is a continuous quantity or a shape that tiles cannot show. Even then, keep it inside the frame with the counter on top.
- Use a real photo only to show that a physical thing exists. Show it in grayscale in a `.photo-stage` and swap it with a picker. Never use generated images.
- Give each color one meaning for the whole page, with the roles in the template. Never use a role color to mark categories. Color SVG with `var(--token)` and theme classes so both themes work without a redraw.

## Controls

- Name every control with a verb or a view. Use one of these patterns.
  - A two-way toggle between views. Tiles change state one at a time about 110 ms apart, and the counter counts.
  - A run sequence. `Run the task` plays the example step by step, with captions such as `Step 2 of 5 · ...`. It pauses at the decision, enables the two choices such as Approve and Deny, and plays each choice to a different end state. The button then reads `Run again`.
  - Run all. Ask the reader to predict in the prose, start the counter at `? of M`, and reveal on the button.
  - A picker of 2 to 4 options.
- Do not use Back and Next steppers or decorative animation. Use a slider only for a continuous quantity.
- Write each run sequence as an `async` function that awaits `wait()` and `glide()`. Bump a generation counter on every reset, and stop after any await where it changed, so Restart works mid-run. Keep the decision buttons disabled until the pause. Demo 2 in the template shows the pattern.
- Animate state changes with class transitions, `tween()`, and `glide()`. The helpers jump to the end state under `prefers-reduced-motion`.

## Text

- Keep prose under about 80 words per section. End the paragraph by telling the reader what to do with the figure, such as "Switch between the two and count what each one can read."
- Write captions as live readouts. Say what just happened, and put the count in bold.
- Label illustrative data in the caption, and once more in the footer note.
- Cite inline with a short link on the publisher name in parentheses. In the source list, write `Title. Publisher, Date.` with the title linked.

## Brand

- Add a brand only when the explainer covers one organization's product and an official mark file is available. The file can be in `assets/brand/` or come from the user. Paste its path into the `brand-mark` and `brand-wordmark` symbols, put the mark in the top bar beside `Product · Topic`, and put the wordmark after the recap. The paths use `currentColor`, so they follow the theme. Never draw, trace, or generate a logo. Without a brand, the top bar reads `Explainer · Topic`.

## Build

1. Copy `templates/page.html` to `index.html`. Copy `assets/fonts/` next to it, and copy any photos into `assets/img/`. Keep CSS and JS inline. Add a CDN library only when it earns its place, such as KaTeX for equations. No build step.
2. Write the hero, then one section per beat in the hub order. Replace every bracketed placeholder. Keep the `data-ste` marks from `references/writing.md` on new blocks.
3. Draw each figure with `fitFig()` and the frame helpers, in CSS pixels at the rendered width, so 14 px labels stay 14 px. Draw shapes and the counter from the same numbers.
4. Support keyboard use, `prefers-reduced-motion`, and widths down to 375 px.

## Check

Done when all of these hold:

- `python scripts/check_text.py index.html` exits 0, and its printed outline tells the story alone.
- The page opens with zero console errors.
- Screenshots at desktop and 375 px widths, in both themes, show no overlap, clipping, unreadable contrast, or diagram text under 12 px.
- Every control was used once, including Restart during a run and each decision choice. Each one ended in the correct state, counter, and caption.
