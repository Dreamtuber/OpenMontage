#!/bin/bash
set -euo pipefail
mkdir -p renders
ffmpeg -v error -y -framerate "${1:-60}" -i finished60/f%04d.png -vf "scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -threads 6 -preset fast -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "renders/Sunbird-${1:-60}.mp4"
