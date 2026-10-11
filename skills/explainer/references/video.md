# Video mode

Read when the hub routes to video. Keep 3Blue1Brown pacing and transforms on the shared dark theme, not its black background. Animate with Manim Community Edition and narrate with the built-in text-to-speech tool. Do not add external voice services or ask for new API keys. Rendering is local, so length has no per-second cost.

## Style

- Dark and precise. `TimedScene` puts the dark page color with a faint teal center light behind every scene. Use the role colors in `templates/explainer_scene.py`, the same values as the dark web page. Keep each color to one meaning for the whole video.
- Minimal on-screen text. Use `title()` (PPLX Serif, light) for the question and recap and `label()` (PPLX Sans) for everything else. Attach labels to objects. Show an equation only after the visual makes it obvious, on a `card()`.
- Build depth with hairlines and tone, never with bloom. Draw main lines at `STROKE` and hairlines at 1.2. Fill main areas at about 7 percent opacity. Put `halo()` only on the FOCUS object or the active state, at most two per scene. Move with `rate_func=EASE`. Clear a scene with `FadeOut(*self.content())` so the backdrop stays.
- Move between representations with `Transform` or `ReplacementTransform` instead of cutting. Shape becomes graph becomes equation.
- One idea per scene. Build objects step by step. Use the camera to focus.
- Narration talks to the viewer, asks the question before the answer, and points at what is on screen ("notice that...").
- Voice only. No music bed.
- Length 60 to 180 seconds unless the user asks otherwise. Plan 120 to 360 words. Aoede reads about 2 words per second (measured 2026-10-06, re-measure if the TTS model changes).

## Pipeline

1. **Setup.** If Manim is missing, run `pip install "manim==0.21.*"`, the only version tested. If `fc-list | rg -i pplx` misses PPLX Serif or PPLX Sans, run `pip install fonttools brotli`, then `python scripts/install_fonts.py`. It converts the bundled fonts to TTF and writes them to `~/.local/share/fonts/`, the only write outside the project folder. Remove them with `rm ~/.local/share/fonts/PPLX-*.ttf`.
   Run `which latex`. If it is absent, use `title()` with Unicode math (x², π, √, ½, ×) instead of `MathTex` or `Tex`.
2. **Script.** Write `narration.txt` with one paragraph per scene and a blank line between paragraphs. Write a matching scene plan with the visual beats for each paragraph.
3. **Check.** Run `python scripts/check_text.py narration.txt`. Fix every error. If the printed outline does not tell the story alone, rewrite before narrating.
4. **Narrate.** Make one text-to-speech call on the whole file with voice `aoede`, the narration voice the user approved on 2026-09-22. No bracket tags, no speed change. One take keeps tone and pace consistent. If the script exceeds the TTS limit, split at paragraph boundaries into as few takes as possible and concatenate them.
5. **Segment.** Run `python scripts/segment_narration.py narration.mp3 narration.txt segments.json`. It cuts each scene at the pause near its paragraph boundary and records sentence pauses as beats. If it reports too few pauses, rerun with `--min-pause 0.2`.
6. **Animate.** Copy `templates/explainer_scene.py` to `scenes.py`. Write one `TimedScene` subclass per paragraph, named `S01_...`, `S02_...` in order, with `index` set to the paragraph number. Time reveals with `self.wait_until(self.beats[k])`. End every `construct` with `self.finish()`. It pads the scene to its narration and fails if the animation overruns or anything leaves the frame. Each scene renders on its own, so rebuild the previous scene's end state at the start from shared builder functions.
7. **Sample.** Render all scenes fast with `manim -ql scenes.py -a`, then run the step 9 command with `--scenes-dir media/videos/scenes/480p15`. Inspect `checks/sheet.png` and fix layout before the full render.
8. **Render.** Run `manim -qh scenes.py -a` for 1080p.
9. **Assemble.** Run `python scripts/assemble_video.py --scenes-dir media/videos/scenes/1080p60 --audio narration.mp3 --segments segments.json --out explainer.mp4`. Always pass `--scenes-dir`, because `media/videos/` can hold several renders. It joins scenes in name order and normalizes the narration to -16 LUFS in two passes. It fails before encoding if any scene differs from its narration segment by more than 0.1 seconds, and after encoding if video and audio differ by more than 0.5 seconds or loudness lands more than 1 LU off target. It writes one midpoint frame per scene and a 16-frame `sheet.png` to `checks/`.
10. **Inspect.** View `checks/sheet.png` and every scene frame in `checks/`. Fix and re-render only the affected scene with `-qh`, then reassemble with the same `--scenes-dir`.

Done when the assemble script exits 0 and every check frame is clean.

## Failures

- `finish()` raises an overrun: shorten `run_time` values in that scene. Do not edit the audio.
- `finish()` or `wait_until()` raises an off-frame error: move or scale the named object inside the frame.
- A scene count mismatch at assembly: a scene failed to render or is misnamed. Check the `S` prefix and order.
