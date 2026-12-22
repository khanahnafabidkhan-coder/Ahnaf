#!/usr/bin/env bash
# Build the cinematic night-city ad from a talking-head clip and a background plate.
# usage: build.sh SOURCE.mp4 PLATE.jpg OUT.mp4
# Needs: ffmpeg (with libass), Python with torch, opencv-python-headless, scipy;
# RobustVideoMatting cloned at $RVM_DIR with rvm_resnet50.pth beside it;
# fonts Hind Siliguri, Noto Sans Bengali and Montserrat installed.
set -euo pipefail
src=$1 plate=$2 out=$3
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "${WORK_DIR:=build}"; work=$(mktemp -d "$WORK_DIR/run.XXXXXX")   # per-run dir: concurrent builds never share intermediates
START=6.6 END=62.4 PRICE=43.8          # source-video seconds: trim points and price reveal
dur=$(python3 -c "print(round($END-$START,2))")

python "$here/matte.py" "$src" "$work/alpha.raw" resnet50 "${RVM_DIR:-rvm}/rvm_resnet50.pth"
python "$here/comp.py" "$src" "$work/alpha.raw" "$plate" $START $END - |
  ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 720x1280 -r 30 -i - -c:v libx264 -crf 11 -pix_fmt yuv420p "$work/comp.mp4"
python "$here/titles.py" "$work/titles.ass"
python "$here/music.py" "$work/music.wav" "$dur" "$(python3 -c "print($PRICE-$START)")"
ffmpeg -v error -y -ss $START -t "$dur" -i "$src" -vn -ac 2 -af "highpass=f=90,afftdn=nf=-50:nr=14,\
equalizer=f=250:t=q:w=1:g=-2.5,equalizer=f=3200:t=q:w=1.2:g=3,\
acompressor=threshold=-26dB:ratio=3:attack=8:release=120:makeup=2,loudnorm=I=-16:TP=-2,afade=t=in:d=0.15,aresample=48000" "$work/voice.wav"
ffmpeg -v error -y -i "$work/comp.mp4" -i "$work/voice.wav" -i "$work/music.wav" -filter_complex "\
[2:a]volume=0.36[m];[1:a]asplit[v][sc];[m][sc]sidechaincompress=threshold=0.04:ratio=5:attack=40:release=450[md];\
[v][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=9,afade=t=out:st=$(python3 -c "print($dur-1.5)"):d=1.5[a];\
[0:v]scale=1080:1920:flags=lanczos,ass=$work/titles.ass,fade=t=in:d=0.6,fade=t=out:st=$(python3 -c "print($dur-1.2)"):d=1.2,format=yuv420p[vo]" \
  -map "[vo]" -map "[a]" -c:v libx264 -preset slow -crf 20 -maxrate 9M -bufsize 18M -r 30 \
  -c:a aac -b:a 192k -movflags +faststart -shortest "$out"
