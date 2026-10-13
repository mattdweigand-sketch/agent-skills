#!/usr/bin/env python3
"""Cut narration.mp3 into scene segments by aligning the spoken words to narration.txt.

Usage: python scripts/align_narration.py narration.txt narration.mp3 segments.json [--model base.en]

Why: segment_narration.py guesses scene boundaries from silences, and a take with short pauses can land
a boundary one sentence early or late. This script transcribes the take with faster-whisper (word
timestamps), matches the words to the script, and cuts each scene halfway through the gap between the
last word of one paragraph and the first word of the next. Sentence ends inside a paragraph become the
beats that TimedScene.at() uses.

Needs: faster-whisper and numpy (bash scripts/setup_env.sh video installs them), ffmpeg on PATH.
The first run downloads the speech model (base.en is about 145 MB) into the Hugging Face cache.
Output format is the same as segment_narration.py: a list of {scene, start, end, duration, pauses}.
"""
import argparse, json, re, subprocess, sys, tempfile, wave
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("audio"); ap.add_argument("out")
    ap.add_argument("--model", default="base.en", help="faster-whisper model name (default base.en)")
    ap.add_argument("--max-unmatched", type=float, default=0.08, help="fail above this share of script words unmatched")
    a = ap.parse_args()
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper or numpy is missing. Run: bash scripts/setup_env.sh video")

    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", a.audio]).decode())
    with tempfile.TemporaryDirectory() as td:
        wav = str(Path(td) / "n16k.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.audio, "-ar", "16000", "-ac", "1", wav], check=True)
        with wave.open(wav) as w:
            audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, word_timestamps=True, beam_size=5)
    words = [{"w": w.word.strip(), "s": w.start, "e": w.end} for s in segs for w in s.words if w.word.strip()]
    if not words:
        sys.exit("no words recognized in the audio")

    paras = [p for p in Path(a.script).read_text().split("\n\n") if p.strip()]
    tok = lambda t: re.findall(r"[A-Za-z0-9][A-Za-z0-9'.\-]*", t)
    norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
    script = []  # (paragraph, sentence, word)
    for pi, p in enumerate(paras):
        for si, snt in enumerate([x for x in re.split(r"(?<=[.?!])\s+", p.strip()) if x]):
            script += [(pi, si, w) for w in tok(snt)]

    # Monotone greedy match: each script word takes the first ASR word within a small window whose
    # first four letters agree. Numbers spoken as words and words the recognizer drops stay unmatched.
    i, matched = 0, []
    for pi, si, w in script:
        n, hit = norm(w), None
        for j in range(i, min(i + 6, len(words))):
            aw = norm(words[j]["w"])
            if aw and n and (aw.startswith(n[:4]) or n.startswith(aw[:4])):
                hit = j; break
        matched.append((pi, si, hit))
        if hit is not None:
            i = hit + 1
    unmatched = sum(1 for m in matched if m[2] is None)
    share = unmatched / max(1, len(script))
    if share > a.max_unmatched:
        sys.exit(f"{unmatched} of {len(script)} script words did not match the audio ({share:.0%}). "
                 f"Check that narration.txt is the text that was narrated.")

    P = len(paras)
    starts, ends, sent_ends = [], [], []
    for pi in range(P):
        ws = [words[m[2]] for m in matched if m[0] == pi and m[2] is not None]
        if not ws:
            sys.exit(f"paragraph {pi + 1} matched no words")
        starts.append(ws[0]["s"]); ends.append(ws[-1]["e"])
        by_sentence = {}
        for m in matched:
            if m[0] == pi and m[2] is not None:
                by_sentence.setdefault(m[1], []).append(words[m[2]])
        sent_ends.append([v[-1]["e"] for _, v in sorted(by_sentence.items())])
    segments = []
    for pi in range(P):
        st = 0.0 if pi == 0 else round((ends[pi - 1] + starts[pi]) / 2, 2)
        en = round(duration, 2) if pi == P - 1 else round((ends[pi] + starts[pi + 1]) / 2, 2)
        pauses = [round(float(t - st), 2) for t in sent_ends[pi][:-1]]
        segments.append({"scene": pi + 1, "start": st, "end": en, "duration": round(en - st, 2), "pauses": pauses})
    Path(a.out).write_text(json.dumps(segments, indent=1))
    print(f"{len(words)} words recognized, {len(script) - unmatched} of {len(script)} script words matched")
    for s in segments:
        print(f"scene {s['scene']:>2}  {s['start']:7.2f} - {s['end']:7.2f}  {s['duration']:6.2f}s  beats {s['pauses']}")


if __name__ == "__main__":
    main()
