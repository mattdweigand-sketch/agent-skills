# Video mode

Read when the hub routes to video. Keep 3Blue1Brown pacing and transforms on the shared dark theme, not its black background. Animate with Manim Community Edition and narrate with the built-in text-to-speech tool. Do not add external voice services or ask for new API keys. Rendering is local, so length has no per-second cost.

## Style

- Dark and precise. `TimedScene` puts the dark page color with a faint teal center light behind every scene. Use the role colors in `templates/explainer_scene.py`, the same values as the dark web page. Keep each color to one meaning for the whole video.
- Minimal on-screen text. Use `header()` for every scene's eyebrow and title, `title()` alone only for a closing card, `label()` (PPLX Sans) for body text, and `mono()` (PPLX Mono) for eyebrows, zone names, sub-labels and footnotes. Attach labels to objects. Show an equation only after the visual makes it obvious, on a `card()`.
- Build depth with hairlines and tone, never with bloom. Draw main lines at `STROKE` and hairlines at 1.2. Fill main areas at about 7 percent opacity. Put `halo()` only on the FOCUS object or the active state, at most two per scene. Move with `rate_func=EASE`. Clear a scene with `FadeOut(*self.content())` so the backdrop stays.
- Move between representations with `Transform` or `ReplacementTransform` instead of cutting. Shape becomes graph becomes equation.
- One idea per scene. Build objects step by step. Use the camera to focus.
- Narration talks to the viewer, asks the question before the answer, and points at what is on screen ("notice that...").
- Voice only. No music bed.
- Length 60 to 180 seconds unless the user asks otherwise. Plan 160 to 450 words. Aoede reads about 2.7 to 2.9 words per second, and two takes of the same text can differ by 8 percent (measured 2026-10-12, 347 words in 120 s and 129 s). Re-measure if the TTS model changes.

## Composition

Every scene sits on the same grid. These rules came from a video the user called sloppy (2026-10-12): mixed pill widths, diagonal arrows from box edges, content clustered in the top half. Follow them and the layout checks pass first time.

- One `header(eyebrow, title)` top-left per scene: a mono caps eyebrow with the scene number and topic, a serif title under it. No other title styles. Titles are one line and under about 50 characters.
- Compose everything else inside the content area (`CONTENT_TOP` to `CONTENT_BOTTOM`; `footnote()` sits below it). Build the group, then place it on the area's center with `center_content()` or explicit `y` values around `CY`. An empty bottom half is a defect.
- Group related boxes in a `zone(w, h, name)`. The dashed outline and mono caps name tell the viewer what the group is, like the YOU and PERPLEXITY zones on the web page. Lay zones out with `columns()`, with `weights` when one column holds longer text.
- Boxes come from `tile()` (named thing, optional mono sub-label) and `pill()` (short phrase). Every row or stack shares one box size: build the items, then `row()`, `stack()`, or `uniform()`. A pill never straddles a zone edge; give the zone room or shorten the text.
- Connectors come from `connect(a, b)`, which runs left to right from `a` to `b` and raises when `b` is not to the right with room for an arrow (about 0.45 units): horizontal, or an orthogonal elbow when centers differ. Never a diagonal line. Put a `Dot` in FOCUS on a connector to mark a gate. The layout checks do not see lines, so route connectors between neighbouring zones, never across one.
- One type scale, `T`: eyebrow 16, title 40, body 22, tile 22, sub 15, pill 20, caption 18, note 14. Do not pass other sizes. Captions (`caption()`) sit directly under the thing they describe; sources go in `footnote()` bottom-right.
- Recolor state with `set_state()` (FOCUS for the active thing, CONTRAST for the problem), not by rebuilding.
- At most about twelve text objects on screen at once. If a scene needs more, split it or fade the first half before the second.

## Pipeline

1. **Setup.** Run `bash scripts/setup_env.sh video`. It confirms or installs ffmpeg, the Cairo and Pango headers, Manim 0.21 (the only version tested), faster-whisper for the aligner, and the PPLX fonts, and prints a pass or fail line for each. Font files go to `~/.local/share/fonts/`, the only write outside the project folder; remove them with `rm ~/.local/share/fonts/PPLX-*.ttf`.
   Run `which latex`. If it is absent, use `title()` with Unicode math (x², π, √, ½, ×) instead of `MathTex` or `Tex`.
2. **Script.** Write `narration.txt` with one paragraph per scene and a blank line between paragraphs. Write a matching scene plan with the visual beats for each paragraph.
3. **Check.** Run `python scripts/check_text.py narration.txt`. Fix every error. If the printed outline does not tell the story alone, rewrite before narrating.
4. **Narrate.** Make one text-to-speech call on the whole file with voice `aoede`, the narration voice the user approved on 2026-09-22. No bracket tags, no speed change. One take keeps tone and pace consistent. If the script exceeds the TTS limit, split at paragraph boundaries into as few takes as possible and concatenate them. The tool writes `narration.mp3` to the workspace root, not beside the text file. Move it into the video folder before segmenting, so it is not left in a repository.
5. **Segment.** Run `python scripts/align_narration.py narration.txt narration.mp3 segments.json`. It transcribes the take with word timestamps, matches the words to the script, cuts each scene halfway through the gap between paragraphs, and records sentence ends as beats. It prints every scene's span; read them against the script before you animate. The first run downloads the base.en speech model (about 145 MB). If the aligner cannot run, fall back to `python scripts/segment_narration.py narration.mp3 narration.txt segments.json`, which guesses boundaries from silences and can land one sentence early or late on a take with short pauses.
6. **Animate.** Copy `templates/explainer_scene.py` to `scenes.py` and delete `ExampleScene`. Write one `TimedScene` subclass per paragraph, named `S01_...`, `S02_...` in order, with `index` set to the paragraph number, following the Composition rules above. Time reveals with `self.wait_until(self.at(k, frac))`, which returns beat `k` when the narration has that many pauses and otherwise `frac` of the scene length. A fresh take can change the pause count of a paragraph, so a bare `self.beats[k]` can raise or mistime. Build any box that holds text with `labeled_box()`, which sizes the box to the text, or wrap the text to a fixed width with `wrap_text()`. Manim's `Text` never wraps and a fixed-width box does not grow. End every `construct` with `self.finish()`. It pads the scene to its narration and fails if the animation overruns, anything leaves the frame, a `Text` (every `label()` and `title()`) crosses the border of any box, a box crosses the border of another box without sitting fully inside it, or two texts overlap. The same checks run at every `wait_until()`. A tag that sits on a box edge therefore fails; place it fully inside or fully outside. PPLX Sans has no check-mark glyph (✓ renders as a blank), so write the word or draw a short `Line` pair instead. Each scene renders on its own, so rebuild the previous scene's end state at the start from shared builder functions.
7. **Sample.** Render all scenes fast with `bash scripts/render_scenes.sh ql`, then run the step 9 command with `--scenes-dir out_ql`. Inspect `checks/sheet.png` and fix layout before the full render.
8. **Render.** Run `bash scripts/render_scenes.sh qh` for 1080p. It runs one manim process per scene in parallel, each with its own `media_<Scene>/` directory, and collects the files into `out_qh/`. Separate media directories matter: parallel processes that share `media/` race on the text cache in `media/texts/` and a scene can render with another scene's glyphs. Run renders in the foreground and wait for them. A render that is backgrounded from a shell call can be killed when the call returns, and the truncated partial files then break the next render with `Invalid data found when processing input`; delete that scene's `media_<Scene>/` folder and rerender.
9. **Assemble.** Run `python scripts/assemble_video.py --scenes-dir out_qh --audio narration.mp3 --segments segments.json --out explainer.mp4`. Always pass `--scenes-dir`, because a folder can hold several renders. It joins scenes in name order and normalizes the narration to -16 LUFS in two passes. It fails before encoding if any scene differs from its narration segment by more than 0.1 seconds, and after encoding if video and audio differ by more than 0.5 seconds or loudness lands more than 1 LU off target. It writes one midpoint frame per scene and a 16-frame `sheet.png` to `checks/`.
10. **Inspect.** View `checks/sheet.png` and every scene frame in `checks/`, then pull two more frames per scene at other points (`ffmpeg -ss <t> -i explainer.mp4 -frames:v 1 f.png`) and look at them at full size. One midpoint frame per scene missed border spills on 2026-10-12. Fix and re-render only the affected scene with `manim -qh --disable_caching --media_dir media_<Scene> scenes.py <Scene>`, copy it into `out_qh/`, then reassemble.

Done when the assemble script exits 0 and every check frame is clean.

## Failures

- `finish()` raises an overrun: shorten `run_time` values in that scene. Do not edit the audio.
- `finish()` or `wait_until()` raises an off-frame error: move or scale the named object inside the frame.
- It raises a border or overlap error naming a text: rebuild the box with `labeled_box()`, wrap the text with `wrap_text()`, widen the box, or move the text. Do not shrink the text to make it fit.
- It raises a border error naming two boxes: a pill or tile straddles a card edge. Widen the card or move the inner box so it sits fully inside with clearance.
- `align_narration.py` reports many unmatched words: `narration.txt` is not the text that was narrated, or the take is a different file. Fix the mismatch rather than lowering `--max-unmatched`.
- A scene count mismatch at assembly: a scene failed to render or is misnamed. Check the `S` prefix and order.
