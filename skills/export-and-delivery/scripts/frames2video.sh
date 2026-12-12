#!/usr/bin/env bash
# Turn a numbered PNG sequence into delivery files.
# usage: frames2video.sh <dir-with-frame_%04d.png or pattern> <out-basename> [fps=30] [formats=mp4,webm,gif] [loops=1]
#   pattern defaults to <dir>/frame_%04d.png; pass a full printf pattern to override.
#   loops=N repeats the sequence N times (for a seamless loop that should run longer).
set -euo pipefail
IN="$1"; OUT="$2"; FPS="${3:-30}"; FORMATS="${4:-mp4,webm,gif}"; LOOPS="${5:-1}"
[[ "$IN" == *%* ]] && PAT="$IN" || PAT="$IN/frame_%04d.png"
STREAM_LOOP=$((LOOPS - 1))
IFS=, read -ra F <<<"$FORMATS"
for f in "${F[@]}"; do case "$f" in
  mp4)  # H.264, yuv420p for every player; even dimensions forced; faststart for web
    ffmpeg -y -loglevel error -stream_loop "$STREAM_LOOP" -framerate "$FPS" -i "$PAT" \
      -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p \
      -movflags +faststart "$OUT.mp4" ;;
  prores) # ProRes 422 HQ for media servers / editing (Resolume, Millumin, Premiere)
    ffmpeg -y -loglevel error -stream_loop "$STREAM_LOOP" -framerate "$FPS" -i "$PAT" \
      -c:v prores_ks -profile:v 3 -pix_fmt yuv422p10le "$OUT.mov" ;;
  webm) ffmpeg -y -loglevel error -stream_loop "$STREAM_LOOP" -framerate "$FPS" -i "$PAT" \
      -c:v libvpx-vp9 -b:v 0 -crf 32 -pix_fmt yuv420p "$OUT.webm" ;;
  gif)  # two-pass palette: much better colour than a direct gif encode
    ffmpeg -y -loglevel error -framerate "$FPS" -i "$PAT" \
      -vf "fps=$(( FPS > 25 ? 25 : FPS )),scale='min(720,iw)':-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" \
      -loop 0 "$OUT.gif" ;;
  *) echo "unknown format $f" >&2; exit 2 ;;
esac; echo "wrote $OUT.${f/prores/mov}"; done
