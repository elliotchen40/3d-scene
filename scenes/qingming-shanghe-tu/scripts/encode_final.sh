#!/usr/bin/env bash
# Encode the rendered 960x540 frame sequence into the deliverable films.
set -euo pipefail
cd "$(dirname "$0")/.."
FPS=24
IN="renders/film/f_%04d.png"
mkdir -p video

# 1) 1080p master (native-ish, light sharpen)
ffmpeg -y -framerate $FPS -i "$IN" \
  -vf "scale=1920:1080:flags=lanczos,unsharp=5:5:0.5:5:5:0.0" \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -movflags +faststart \
  video/qingming-shanghe-tu_1080p.mp4

# 2) 4K deliverable (upscaled from the 960x540 render)
ffmpeg -y -framerate $FPS -i "$IN" \
  -vf "scale=3840:2160:flags=lanczos,unsharp=5:5:0.7:5:5:0.0" \
  -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p -movflags +faststart \
  video/qingming-shanghe-tu_4k.mp4

# 3) contact sheet of the seven shots (for docs)
ffmpeg -y -i video/qingming-shanghe-tu_1080p.mp4 \
  -vf "select='eq(n\,108)+eq(n\,324)+eq(n\,540)+eq(n\,756)+eq(n\,972)+eq(n\,1170)+eq(n\,1350)',scale=640:360,tile=4x2" \
  -frames:v 1 video/contact_sheet.jpg

ls -la video/
