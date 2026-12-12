#!/usr/bin/env bash
# Sandbox QA node script: 16 evenly spaced frames of one video (asset key "c") in a 4x4 grid.
# View the result with creative_get_generations; the local shell cannot download ElevenLabs files.
set -euo pipefail
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$C")
ffmpeg -v error -i "$C" -vf "fps=16/$d,scale=320:180,tile=4x4" -frames:v 1 "$OUT/q.png"
