#!/usr/bin/env python3
"""Split one narration take into per-scene durations.

Usage: segment_narration.py NARRATION_AUDIO NARRATION_TXT OUT_JSON [--noise -35dB] [--min-pause 0.3]

NARRATION_TXT holds one paragraph per scene, separated by blank lines.
Each scene boundary is cut at the longest pause near the position
predicted by cumulative word count (nearest pause as fallback). Output JSON is a list of
{scene, start, end, duration, pauses} where pauses are pause midpoints
(seconds from scene start) usable as sentence beats.
"""
import argparse
import json
import re
import subprocess
import sys


def audio_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def detect_pauses(path, noise, min_pause):
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-af",
         f"silencedetect=noise={noise}:d={min_pause}", "-f", "null", "-"],
        capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"ffmpeg failed on {path} (exit {proc.returncode}). Fix the audio file before segmenting.\n"
                 + proc.stderr.strip()[-800:])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", proc.stderr)]
    return [(s, e) for s, e in zip(starts, ends)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--noise", default="-35dB")
    ap.add_argument("--min-pause", type=float, default=0.3)
    a = ap.parse_args()

    paragraphs = [p for p in re.split(r"\n\s*\n", open(a.script, encoding="utf-8").read()) if p.strip()]
    words = [len(p.split()) for p in paragraphs]
    total = audio_duration(a.audio)
    # Ignore leading and trailing silence when choosing cuts.
    pauses = [(s, e) for s, e in detect_pauses(a.audio, a.noise, a.min_pause) if s > 0.05 and e < total - 0.05]
    mids = [(s + e) / 2 for s, e in pauses]

    n = len(paragraphs)
    if n > 1 and len(mids) < n - 1:
        sys.exit(f"Found {len(mids)} pauses for {n - 1} scene boundaries. "
                 "Retry with a lower --min-pause, or end each paragraph with a full stop.")

    window = 0.4 * total / n  # paragraph breaks are usually the longest pause near the estimate
    cuts, used, cum = [], set(), 0
    for i in range(n - 1):
        cum += words[i]
        expected = total * cum / sum(words)
        floor = cuts[-1] if cuts else 0.0
        free = [j for j, m in enumerate(mids) if j not in used and m > floor]
        if not free:
            sys.exit(f"No pause available after {floor:.2f}s for boundary {i + 1}.")
        near = [j for j in free if abs(mids[j] - expected) <= window]
        if near:
            j = max(near, key=lambda k: pauses[k][1] - pauses[k][0])
        else:
            j = min(free, key=lambda k: abs(mids[k] - expected))
        used.add(j)
        cuts.append(mids[j])

    bounds = [0.0] + cuts + [total]
    segments = []
    for i in range(n):
        start, end = bounds[i], bounds[i + 1]
        beats = [round(m - start, 2) for k, m in enumerate(mids) if k not in used and start < m < end]
        segments.append({"scene": i + 1, "start": round(start, 3), "end": round(end, 3),
                         "duration": round(end - start, 3), "pauses": beats})

    json.dump(segments, open(a.out, "w"), indent=2)
    for s in segments:
        print(f"scene {s['scene']:>2}  {s['start']:7.2f} to {s['end']:7.2f}  ({s['duration']:.2f}s)  "
              f"words={words[s['scene'] - 1]}")
    print(f"total {total:.2f}s, {n} scenes -> {a.out}")


if __name__ == "__main__":
    main()
