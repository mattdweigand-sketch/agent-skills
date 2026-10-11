#!/usr/bin/env python3
"""Join rendered scenes with the narration and check the result.

Usage: assemble_video.py --audio NARRATION --segments segments.json --out explainer.mp4 [--scenes-dir DIR]

Concatenates S*.mp4 in name order from DIR (default: the newest Manim render
folder under media/videos/), adds the narration normalized to -16 LUFS with
two-pass loudnorm, and fails if video and audio durations differ by more than
0.5 s or measured loudness is more than 1 LU off target. Writes one midpoint
frame per scene and a 16-frame sheet (checks/sheet.png) for visual review.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

TARGET_I, TARGET_TP, TARGET_LRA = -16.0, -1.5, 11.0


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def duration(path, stream=None):
    cmd = ["ffprobe", "-v", "error"]
    if stream:
        cmd += ["-select_streams", stream, "-show_entries", "stream=duration"]
    else:
        cmd += ["-show_entries", "format=duration"]
    out = run(cmd + ["-of", "csv=p=0", path])
    return float(out.stdout.strip().splitlines()[0])


def loudness(path):
    """Return loudnorm's JSON measurement for the first audio stream of path."""
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-map", "0:a:0", "-af",
                           f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True)
    return json.loads(re.findall(r"\{[^{}]*\}", proc.stderr)[-1])


def newest_render_dir():
    dirs = [d for d in glob.glob("media/videos/*/*/") if glob.glob(os.path.join(d, "S*.mp4"))]
    if not dirs:
        sys.exit("No rendered scenes under media/videos/. Render first or pass --scenes-dir.")
    return max(dirs, key=lambda d: max(os.path.getmtime(f) for f in glob.glob(os.path.join(d, "S*.mp4"))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes-dir")
    ap.add_argument("--audio", required=True)
    ap.add_argument("--segments", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--checks", default="checks")
    a = ap.parse_args()

    scenes_dir = a.scenes_dir or newest_render_dir()
    scenes = sorted(glob.glob(os.path.join(scenes_dir, "S*.mp4")))
    segments = json.load(open(a.segments))
    print(f"scenes from {scenes_dir}")
    if len(scenes) != len(segments):
        sys.exit(f"{len(scenes)} scene files but {len(segments)} narration segments. "
                 "Render every scene, named S01_..., S02_..., before assembling.")
    bad = [(os.path.basename(s), round(duration(s) - g["duration"], 2)) for s, g in zip(scenes, segments)
           if abs(duration(s) - g["duration"]) > 0.1]
    if bad:
        sys.exit(f"Scene lengths differ from their narration segments by more than 0.1 s "
                 f"(file, seconds over): {bad}. Fix the scene durations before assembling.")

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for s in scenes:
            f.write(f"file '{os.path.abspath(s)}'\n")
        listfile = f.name

    m = loudness(a.audio)
    norm = (f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:measured_I={m['input_i']}:"
            f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
            f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile, "-i", a.audio,
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
         "-af", norm, "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", a.out])

    v, au = duration(a.out, "v:0"), duration(a.audio)
    lufs = float(loudness(a.out)["input_i"])
    os.makedirs(a.checks, exist_ok=True)
    for seg in segments:
        t = (seg["start"] + seg["end"]) / 2
        run(["ffmpeg", "-y", "-ss", f"{t:.2f}", "-i", a.out, "-frames:v", "1",
             os.path.join(a.checks, f"scene{seg['scene']:02d}.png")])
    run(["ffmpeg", "-y", "-i", a.out, "-vf", f"fps=16/{v:.3f},scale=480:-1,tile=4x4",
         "-frames:v", "1", os.path.join(a.checks, "sheet.png")])

    print(f"video {v:.2f}s, narration {au:.2f}s, delta {v - au:+.2f}s")
    print(f"loudness {lufs:.1f} LUFS (target {TARGET_I:.0f})")
    print(f"{len(segments)} scene frames and sheet.png in {a.checks}/")
    errors = []
    if abs(v - au) > 0.5:
        errors.append(f"Total duration mismatch. Video {v:.2f}s, narration {au:.2f}s.")
    if abs(lufs - TARGET_I) > 1.0:
        errors.append(f"Loudness {lufs:.1f} LUFS is more than 1 LU from {TARGET_I:.0f}.")
    if errors:
        sys.exit("\n".join(errors))


if __name__ == "__main__":
    main()
