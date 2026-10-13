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
MONO = "PPLX Mono Beta v0 VF" if "PPLX Mono Beta v0 VF" in _FONTS else "monospace"
if SANS == "sans-serif" or SERIF == "serif" or MONO == "monospace":
    print("WARNING: theme fonts missing. Run python scripts/install_fonts.py per references/video.md step 1.")

config.background_color = BG
SEGMENTS = json.loads(Path(os.environ.get("SEGMENTS", "segments.json")).read_text())
SAFE_MARGIN = 0.25  # scene units kept clear at each frame edge
FIT_PAD = 0.06      # scene units a text or nested box must keep clear inside the box around it

# Type scale. One size per role; do not invent others. Sizes are Manim font_size values.
T = dict(eyebrow=16, title=40, body=22, tile=22, sub=15, pill=20, caption=18, note=14)
# Content area under the header block. Compose inside it and center the group with center_content().
CONTENT_TOP, CONTENT_BOTTOM, CONTENT_LEFT, CONTENT_RIGHT = 1.9, -3.4, -6.6, 6.6  # footnote() sits below this
CY = (CONTENT_TOP + CONTENT_BOTTOM) / 2  # vertical center of the content area


def label(text, size=None, color=MUTED, **kw):
    """Sans label for objects, axes and readouts."""
    return Text(text, font=SANS, font_size=size or T["body"], color=color, **kw)


def title(text, size=None, color=TEXT, weight=LIGHT, **kw):
    """Light serif line for a scene's question or recap."""
    return Text(text, font=SERIF, font_size=size or T["title"], color=color, weight=weight, **kw)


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


def wrap_text(text, size=None, max_w=3.0, font=None, color=None, line_gap=0.08, **kw):
    """Sans text wrapped by measured width into as many lines as needed. Returns a VGroup of lines.
    Use it when a box has a fixed width. Manim's Text never wraps on its own."""
    font, color, size = font or SANS, color or MUTED, size or T["body"]
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if Text(trial, font=font, font_size=size, **kw).width <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    group = VGroup(*[Text(l, font=font, font_size=size, color=color, **kw) for l in lines])
    return group.arrange(DOWN, buff=line_gap, aligned_edge=LEFT)


def labeled_box(text, size=None, pad=0.3, color=PRIMARY, fill=0.1, min_w=0.0, min_h=0.0, sub=None, sub_size=None,
                stroke=1.2, corner=0.14, text_color=None):
    """A rounded box sized to its text, so the text can never spill past it.
    Returns VGroup(box, text[, sub]). Give min_w to align a row of boxes to one width."""
    t = Text(text, font=SANS, font_size=size or T["tile"], color=text_color or TEXT)
    inner = VGroup(t)
    if sub:
        inner.add(Text(sub, font=SANS, font_size=sub_size or T["sub"], color=MUTED))
        inner.arrange(DOWN, buff=0.08)
    w = max(min_w, inner.width + pad * 2)
    h = max(min_h, inner.height + pad * 1.2)
    r = RoundedRectangle(width=w, height=h, corner_radius=corner, stroke_color=color, stroke_width=stroke,
                         fill_color=color, fill_opacity=fill)
    inner.move_to(r)
    return VGroup(r, *inner)


def fit_in(text, box, pad=0.1):
    """Raise at build time when text (a Text or a wrap_text group) does not fit inside box with pad on every side.
    Use after placing text in a fixed-size box. TimedScene repeats the check at every wait_until() and finish()."""
    over = max(box.get_left()[0] + pad - text.get_left()[0], text.get_right()[0] - (box.get_right()[0] - pad),
               box.get_bottom()[1] + pad - text.get_bottom()[1], text.get_top()[1] - (box.get_top()[1] - pad))
    if over > 0.01:
        shown = getattr(text, "original_text", None) or getattr(text, "text", None) or " ".join(
            getattr(t, "original_text", getattr(t, "text", "")) for t in text)
        raise ValueError(f"text {shown!r} spills {over:.2f} units past its box. Widen the box, wrap_text(), or shorten it.")
    return text


def mono(text, size=None, color=MUTED, caps=True, **kw):
    """Mono label for eyebrows, zone names, tile sub-labels and footnotes. Caps by default."""
    return Text(text.upper() if caps else text, font=MONO, font_size=size or T["note"], color=color, **kw)


def header(eyebrow_text, title_text):
    """Top-left header block: mono caps eyebrow (scene number and topic) over a serif title.
    Every scene uses one; the content area starts at CONTENT_TOP below it."""
    e = mono(eyebrow_text, T["eyebrow"])
    t = title(title_text, T["title"])
    g = VGroup(e, t).arrange(DOWN, buff=0.18, aligned_edge=LEFT)
    return g.to_corner(UL, buff=0.55)


def caption(text, color=TEXT_2, max_w=None):
    """Body-size caption under the thing it describes. Wraps when max_w is given."""
    return wrap_text(text, T["caption"], max_w, color=color) if max_w else label(text, T["caption"], color)


def footnote(text):
    """Source line in the bottom-right corner, mono, not caps. Sits below CONTENT_BOTTOM."""
    return mono(text, T["note"], MUTED, caps=False).to_corner(DR, buff=0.3)


def pill(text, color=PRIMARY, fill=0.1, pad=0.3, h=0.56):
    """Rounded pill for a short noun phrase. Returns VGroup(box, text); the box is index 0."""
    t = Text(text, font=SANS, font_size=T["pill"], color=TEXT)
    r = RoundedRectangle(width=t.width + pad * 2, height=max(h, t.height + 0.3), corner_radius=0.28,
                         stroke_color=color, stroke_width=1.2, fill_color=color, fill_opacity=fill)
    return VGroup(r, t.move_to(r))


def tile(name, sub=None, w=2.6, h=1.0, color=SECONDARY, fill=0.08):
    """Named box with an optional mono sub-label, like the web page's tiles. Grows past w or h when the text needs it.
    Returns VGroup(box, name[, sub]); the box is index 0."""
    t = Text(name, font=SANS, font_size=T["tile"], color=TEXT)
    inner = VGroup(t)
    if sub:
        inner.add(mono(sub, T["sub"], MUTED, caps=False))
        inner.arrange(DOWN, buff=0.1)
    r = RoundedRectangle(width=max(w, inner.width + 0.5), height=max(h, inner.height + 0.4), corner_radius=0.14,
                         stroke_color=color, stroke_width=1.2, fill_color=color, fill_opacity=fill)
    inner.move_to(r)
    return VGroup(r, *inner)


def set_state(item, color, fill):
    """Recolor a pill or tile in place (box at index 0)."""
    item[0].set_stroke(color).set_fill(color, fill)
    return item


def zone(w, h, name=None):
    """Dashed region that groups related boxes, with a mono caps name inside its top-left corner.
    Returns VGroup(box, dashes[, name]); the box is index 0 and is invisible but still checked as a box,
    so a pill that straddles the zone edge fails the fit check."""
    r = RoundedRectangle(width=w, height=h, corner_radius=0.16, stroke_opacity=0, fill_opacity=0)
    r.is_zone = True
    dashes = DashedVMobject(RoundedRectangle(width=w, height=h, corner_radius=0.16, stroke_color=LINE_STRONG, stroke_width=1.2,
                                             fill_opacity=0), num_dashes=max(12, int((w + h) * 5)), dashed_ratio=0.6)
    g = VGroup(r, dashes)
    if name:
        g.add(mono(name, T["note"]).move_to(r.get_corner(UL) + RIGHT * 0.3 + DOWN * 0.3, aligned_edge=UL))
    return g


def columns(n, gap=0.5, left=CONTENT_LEFT, right=CONTENT_RIGHT, weights=None):
    """Column centers and widths across the content area. weights sets relative widths, default equal."""
    weights = weights or [1] * n
    unit = (right - left - gap * (n - 1)) / sum(weights)
    out, x = [], left
    for wt in weights:
        cw = unit * wt
        out.append((x + cw / 2, cw))
        x += cw + gap
    return out


def uniform(items, w=None, h=None):
    """Give every pill or tile the same box size (the largest by default) so a row or stack lines up.
    Rebuilds each box instead of stretching it, so corners stay round."""
    w = w or max(i[0].width for i in items)
    h = h or max(i[0].height for i in items)
    for it in items:
        old, c = it[0], it.get_center()
        new = RoundedRectangle(width=w, height=h, corner_radius=min(old.corner_radius, h / 2), stroke_color=old.get_stroke_color(),
                               stroke_width=old.get_stroke_width(), fill_color=old.get_fill_color(), fill_opacity=old.get_fill_opacity())
        it.submobjects[0] = new.move_to(c)
    return items


def stack(items, gap=0.14, w=None):
    """Uniform pills or tiles in a column."""
    uniform(items, w)
    return VGroup(*items).arrange(DOWN, buff=gap)


def row(items, gap=0.3, w=None, h=None):
    """Uniform pills or tiles in a row."""
    uniform(items, w, h)
    return VGroup(*items).arrange(RIGHT, buff=gap)


def connect(a, b, color=LINE_STRONG, buff=0.12):
    """Connector from a's right edge to b's left edge, so b must sit to the right of a. Horizontal when the
    centers share a y, otherwise an orthogonal elbow. Never diagonal. Returns a VGroup so it can be Created or
    faded as one object. Raises when b is not to the right, because the path would cross a box."""
    if b.get_left()[0] <= a.get_right()[0] + 2 * buff + 0.2:
        raise ValueError("connect(a, b): b must be to the right of a with room for an arrow. Reorder the boxes or widen the gap.")
    start, end = a.get_right() + RIGHT * buff, b.get_left() + LEFT * buff
    if abs(start[1] - end[1]) < 0.05:
        return VGroup(Arrow(start, end, buff=0, stroke_width=1.5, color=color, max_tip_length_to_length_ratio=0.25, tip_length=0.18))
    mx = (start[0] + end[0]) / 2
    path = VMobject(stroke_color=color, stroke_width=1.5).set_points_as_corners([start, [mx, start[1], 0], [mx, end[1], 0]])
    tip = Arrow([mx, end[1], 0], end, buff=0, stroke_width=1.5, color=color, max_tip_length_to_length_ratio=0.35, tip_length=0.18)
    return VGroup(path, tip)


def center_content(group):
    """Move a composed group to the center of the content area, where the eye expects it."""
    return group.move_to([0, (CONTENT_TOP + CONTENT_BOTTOM) / 2, 0])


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
    """Pads each scene to its narration length. Fails on overrun, off-frame content, text or boxes that cross a box border, and overlapping texts."""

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
        self.check_fit()

    def check_fit(self):
        """Fail when a visible Text crosses the border of any box, when two boxes cross each other's borders,
        or when two visible Texts overlap. Only Text is checked, not Paragraph or MarkupText. A box is any visible
        Rectangle (not a BackgroundRectangle) at least 0.3 units on each side. A box inside another box must sit
        fully inside it with FIT_PAD clearance, so a pill that straddles a card edge fails."""
        def bb(m):
            return m.get_left()[0], m.get_right()[0], m.get_bottom()[1], m.get_top()[1]

        def inter(a, b):
            return min(a[1], b[1]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[2], b[2])

        def contains(outer, inner, pad):
            return (outer[0] + pad <= inner[0] and inner[1] <= outer[1] - pad
                    and outer[2] + pad <= inner[2] and inner[3] <= outer[3] - pad)

        def shown(t):
            return getattr(t, "original_text", t.text)[:40]

        texts, boxes = [], []
        for mob in self.content():
            for m in mob.get_family():
                if isinstance(m, Text) and m.text.strip() and m.get_fill_opacity() > 0.05 and any(len(g.points) for g in m.get_family()):
                    texts.append(m)
                elif (isinstance(m, Rectangle) and not isinstance(m, (Text, BackgroundRectangle)) and len(m.points)
                      and m.width > 0.3 and m.height > 0.3
                      and (m.get_stroke_opacity() > 0.05 or m.get_fill_opacity() > 0.05 or getattr(m, "is_zone", False))):
                    boxes.append(m)
        name = type(self).__name__
        for t in texts:
            tb = bb(t)
            for b in boxes:
                dx, dy = inter(tb, bb(b))
                if dx > 0.02 and dy > 0.02 and not contains(bb(b), tb, FIT_PAD):
                    raise RuntimeError(f"{name}: text {shown(t)!r} crosses the border of a {b.width:.1f}x{b.height:.1f} box "
                                       f"at t={self.time:.2f}s. Use labeled_box() or wrap_text(), widen the box, or move the text.")
        for i, a in enumerate(boxes):
            ab = bb(a)
            for b in boxes[i + 1:]:
                cb = bb(b)
                dx, dy = inter(ab, cb)
                if dx > 0.02 and dy > 0.02 and not contains(ab, cb, FIT_PAD) and not contains(cb, ab, FIT_PAD):
                    raise RuntimeError(f"{name}: boxes {a.width:.1f}x{a.height:.1f} at {a.get_center()[:2].round(2)} and "
                                       f"{b.width:.1f}x{b.height:.1f} at {b.get_center()[:2].round(2)} cross borders at t={self.time:.2f}s. "
                                       f"Nest one fully inside the other or move it.")
        for i, a in enumerate(texts):
            ab = bb(a)
            for c in texts[i + 1:]:
                dx, dy = inter(ab, bb(c))
                if dx > 0.03 and dy > 0.03:
                    raise RuntimeError(f"{name}: texts {shown(a)!r} and {shown(c)!r} overlap at t={self.time:.2f}s. Move one of them.")

    def at(self, k, frac):
        """Beat k when the narration has it, else frac of the scene length.

        A new TTS take can change how many pauses a paragraph has, so scenes
        that index beats directly can break or mistime on a re-take."""
        return self.beats[k] if k < len(self.beats) else self.target * frac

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


class ExampleScene(TimedScene):
    """Reference scene on the grid. Delete it from your scenes.py. It needs a segments.json with a scene 1."""
    index = 1

    def construct(self):
        self.play(FadeIn(header("01 · The example", "One idea, laid out on the grid.")), run_time=0.8)
        cols = columns(2, gap=0.8, weights=[1.0, 1.4])
        left = zone(cols[0][1], 2.6, "you").move_to([cols[0][0], CY, 0])
        right = zone(cols[1][1], 2.6, "system").move_to([cols[1][0], CY, 0])
        ask = tile("the question", None, w=3.0, h=0.9, color=PRIMARY, fill=0.1).move_to(left[0])
        parts = row([pill("search"), pill("model"), pill("answer")]).move_to(right[0].get_center() + DOWN * 0.1)
        self.play(FadeIn(left), FadeIn(ask, shift=UP * 0.1), run_time=0.6, rate_func=EASE)
        self.wait_until(self.at(0, 0.4))
        self.play(FadeIn(right), Create(connect(left[0], right[0])),
                  LaggedStart(*[FadeIn(p, shift=UP * 0.1) for p in parts], lag_ratio=0.15), run_time=0.9, rate_func=EASE)
        set_state(parts[1], FOCUS, 0.25)
        self.play(FadeIn(caption("the model is the part that changes", FOCUS).move_to([0, CY - 1.9, 0])), run_time=0.5)
        self.finish()
