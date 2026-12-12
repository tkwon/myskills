#!/usr/bin/env bash
# Sandbox node script: join scene videos A..E (declare them as video assets a..e) with
# half-second crossfades, encoded once at high quality. Add or remove letters in FILES as needed.
set -euo pipefail
files=("$A" "$B" "$C" "$D" "$E")
n=${#files[@]};args=();fc=''
for ((i=0;i<n;i++)); do args+=(-i "${files[$i]}")
  fc+="[$i:v]fps=24,format=yuv420p,setsar=1,settb=AVTB[v$i];[$i:a]aresample=44100,aformat=channel_layouts=stereo[s$i];"; done
prev=v0;preva=s0;cum=0
for ((i=1;i<n;i++)); do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "${files[$((i-1))]}")
  cum=$(python3 -c "print($cum+$d-0.5)")
  fc+="[$prev][v$i]xfade=transition=fade:duration=0.5:offset=$cum[x$i];[$preva][s$i]acrossfade=d=0.5[y$i];"
  prev=x$i;preva=y$i
done
ffmpeg -v error -y "${args[@]}" -filter_complex "${fc%;}" -map "[$prev]" -map "[$preva]" \
  -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT/out.mp4"
ffprobe -v error -show_entries stream=width,height:format=duration -of default=nw=1 "$OUT/out.mp4"
