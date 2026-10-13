#!/usr/bin/env bash
# Render every TimedScene in scenes.py, one manim process per scene in parallel, each with its own media
# directory, then collect the scene files into out_<quality>/ for assemble_video.py.
#
# Usage: bash scripts/render_scenes.sh ql|qh [scenes.py]
#
# Why one media directory per scene: parallel manim processes that share media/ also share the text cache
# in media/texts/, and two scenes that draw the same Text at the same moment race on the same file
# (seen 2026-10-12). --disable_caching avoids stale partial files from a killed run.
# Run this in the foreground and wait for it. Logs go to logs_<quality>_<Scene>.txt in the current directory,
# and out_<quality>/ is cleared first so a failed scene cannot leave a stale file behind.
set -u
Q="${1:-}"; FILE="${2:-scenes.py}"
case "$Q" in ql) RES=480p15 ;; qh) RES=1080p60 ;; *) printf 'Usage: bash scripts/render_scenes.sh ql|qh [scenes.py]\n' >&2; exit 2 ;; esac
[ -f "$FILE" ] || { printf 'no %s here\n' "$FILE" >&2; exit 2; }
SCENES=$(python3 - "$FILE" <<'PY'
import re, sys
src = open(sys.argv[1]).read()
names = re.findall(r"^class (S\d\d_\w+)\(TimedScene\):", src, re.M)
print(" ".join(sorted(names)))
PY
)
[ -n "$SCENES" ] || { printf 'no S01_... TimedScene classes found in %s\n' "$FILE" >&2; exit 2; }
STEM=$(basename "$FILE" .py)
STATUS="render_${Q}_status.txt"; : > "$STATUS"
rm -rf "out_$Q"; mkdir -p "out_$Q"
for s in $SCENES; do
  ( manim "-$Q" --disable_caching --media_dir "media_$s" "$FILE" "$s" > "logs_${Q}_$s.txt" 2>&1; printf '%s exit %s\n' "$s" "$?" >> "$STATUS" ) &
done
wait
fail=0
for s in $SCENES; do
  if grep -q "^$s exit 0$" "$STATUS" && [ -f "media_$s/videos/$STEM/$RES/$s.mp4" ]; then
    cp "media_$s/videos/$STEM/$RES/$s.mp4" "out_$Q/"
  else
    fail=1; printf 'FAIL  %s  (see logs_%s_%s.txt)\n' "$s" "$Q" "$s"
    grep -m1 -E "^[A-Za-z]+Error:" "logs_${Q}_$s.txt" | cut -c1-200
  fi
done
printf '%s scenes rendered into out_%s/\n' "$(ls "out_$Q" | wc -l)" "$Q"
exit $fail
