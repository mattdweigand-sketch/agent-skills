"""Copy to scenes.py. Write one TimedScene subclass per narration paragraph."""
import json
import os
from pathlib import Path

import manimpango
import numpy as np
from manim import *

# Shared dark theme. Role hex values match the dark tokens in templates/page.html. Keep each color to one meaning across the whole video.
BG = "#091717"          # page
PANEL = "#0E1F1F"       # cards
SURFACE = "#0B363C"     # filled blocks
TEXT = "#FBFAF4"        # titles and emphasis
TEXT_2 = "#A3A3A3"      # body text
MUTED = "#8F8F8F"       # labels and secondary text
LINE = "#2B3736"        # hairlines
LINE_STRONG = "#56605E" # axes and borders
PRIMARY = "#35BDC8"     # main objects
SECONDARY = "#8FA9C4"   # supporting objects
FOCUS = "#F0A35E"       # the thing the viewer should watch right now
CONTRAST = "#F2786D"    # counterexample or error
STROKE = 2.5            # main line weight. Use 1.2 for hairlines.
EASE = rate_functions.ease_in_out_cubic

# PPLX fonts. scripts/install_fonts.py installs them from assets/fonts.
_FONTS = set(manimpango.list_fonts())
SANS = "PPLX Sans Beta v2 VF" if "PPLX Sans Beta v2 VF" in _FONTS else "sans-serif"
SERIF = "PPLX Serif Beta v2 VF" if "PPLX Serif Beta v2 VF" in _FONTS else "serif"
if SANS == "sans-serif" or SERIF == "serif":
    print("WARNING: theme fonts missing. Run python scripts/install_fonts.py per references/video.md step 1.")

config.background_color = BG
SEGMENTS = json.loads(Path(os.environ.get("SEGMENTS", "segments.json")).read_text())
SAFE_MARGIN = 0.25  # scene units kept clear at each frame edge


def label(text, size=28, color=MUTED, **kw):
    """Sans label for objects, axes and readouts."""
    return Text(text, font=SANS, font_size=size, color=color, **kw)


def title(text, size=54, color=TEXT, weight=LIGHT, **kw):
    """Light serif line for a scene's question or recap."""
    return Text(text, font=SERIF, font_size=size, color=color, weight=weight, **kw)


def halo(mob, color=None, spread=2.0, layers=14, opacity=0.5):
    """Soft tinted disc behind the FOCUS object or the active state. Use one or two per scene.
    Group it with its shape so both move together: dot = VGroup(halo(core), core)."""
    color = color or mob.get_color()
    radius = max(mob.width, mob.height) / 2 * spread
    rings = VGroup(*[Circle(radius=radius * i / layers, stroke_width=0).set_fill(color, opacity=opacity / layers)
                     for i in range(layers, 0, -1)])
    return rings.move_to(mob)


def card(width, height, **kw):
    """Panel with a hairline border for grouped content, such as an equation or a legend."""
    return RoundedRectangle(width=width, height=height, corner_radius=0.16, fill_color=PANEL, fill_opacity=1,
                            stroke_color=LINE, stroke_width=1.2, **kw)


def backdrop():
    """Dark page with a faint teal light at the center. TimedScene adds it behind every scene."""
    h, w = config.pixel_height, config.pixel_width
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    light = np.clip(1 - np.hypot((x - w / 2) / (w / 2), (y - 0.40 * h) / (h / 2)) / 1.35, 0, 1) ** 1.5
    edge, center = np.array([9, 23, 23], np.float32), np.array([14, 36, 37], np.float32)
    img = edge + (center - edge) * light[..., None]
    img += np.random.default_rng(0).uniform(-0.8, 0.8, (h, w, 1))  # dither so the gradient does not band
    image = ImageMobject(np.clip(img + 0.5, 0, 255).astype(np.uint8)).set(height=config.frame_height)
    image.is_backdrop = True
    return image


class TimedScene(MovingCameraScene):
    """Pads each scene to its narration length. Fails on overrun or off-frame content."""

    index = 1  # 1-based paragraph number in narration.txt

    def setup(self):
        super().setup()
        self.add(backdrop())

    def content(self):
        """Everything except the backdrop, for example self.play(FadeOut(*self.content()))."""
        return [m for m in self.mobjects if not getattr(m, "is_backdrop", False)]

    @property
    def target(self):
        return SEGMENTS[self.index - 1]["duration"]

    @property
    def beats(self):
        """Pause times (s from scene start) inside this paragraph. Use them to time reveals."""
        return SEGMENTS[self.index - 1]["pauses"]

    def check_frame(self):
        """Fail if any visible object extends past the camera frame minus SAFE_MARGIN."""
        frame = self.camera.frame
        cx, cy, _ = frame.get_center()
        half_w = frame.width / 2 - SAFE_MARGIN
        half_h = frame.height / 2 - SAFE_MARGIN
        for mob in self.content():
            if mob is frame or not any(len(m.points) for m in mob.get_family()):
                continue
            left, right = mob.get_left()[0], mob.get_right()[0]
            bottom, top = mob.get_bottom()[1], mob.get_top()[1]
            over = max(cx - half_w - left, right - cx - half_w, cy - half_h - bottom, top - cy - half_h)
            if over > 0.01:
                raise RuntimeError(f"{type(self).__name__}: {type(mob).__name__} extends {over:.2f} units "
                                   f"past the safe frame at t={self.time:.2f}s. Move or scale it.")

    def wait_until(self, t):
        """Hold until t seconds into the scene, for example self.wait_until(self.beats[0])."""
        self.check_frame()
        if t - self.time > 1 / config.frame_rate:
            self.wait(t - self.time)

    def finish(self):
        over = self.time - self.target
        if over > 0.05:
            raise RuntimeError(f"{type(self).__name__} runs {over:.2f}s past its narration "
                               f"({self.target:.2f}s). Shorten run_time values.")
        self.wait_until(self.target + 0.5 / config.frame_rate)  # round to the nearest frame


class S01_Example(TimedScene):
    index = 1

    def construct(self):
        question = title("Why does this work?")
        self.play(Write(question), run_time=1.5)
        self.wait_until(self.beats[0] if self.beats else 2)
        shape = Circle(radius=1.6, color=PRIMARY, stroke_width=STROKE).set_fill(PRIMARY, 0.07)
        core = Dot(shape.point_at_angle(PI / 4), radius=0.08, color=FOCUS)
        point = VGroup(halo(core), core)
        self.play(question.animate.to_edge(UP).scale(0.6).set_color(MUTED),
                  Create(shape), FadeIn(point, scale=0.5), run_time=1.2, rate_func=EASE)
        self.finish()
