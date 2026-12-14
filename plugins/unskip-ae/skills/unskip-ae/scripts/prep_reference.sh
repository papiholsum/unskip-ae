#!/bin/bash
# Build an analysis pack for one finished edit (reference, or a cut to review).
#   prep_reference.sh <video> <workdir>
# Writes into <workdir>: info.txt, proxy.mp4 (640 px, timecode bar burned at the bottom), audio16k.wav (mono 16 kHz),
# scores.txt (per-frame scene scores), ebur128.log (EBU R128 framelog), .prep_done.  Read-only on <video>.
set -u
. "$(dirname "$0")/env.sh"
in="$1"; d="$2"; mkdir -p "$d"; cd "$d" || exit 1          # cd so filter-graph file paths never need escaping
"$FFPROBE" -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames:format=duration -of default=nw=1 "$in" > info.txt
echo "source=$in" >> info.txt
has_audio=$("$FFPROBE" -v error -select_streams a -show_entries stream=index -of csv=p=0 "$in" | head -1)
VF="[0:v]scale=640:-2:flags=bicubic,split=2[p][s];[s]select='gte(scene,0)',metadata=print:key=lavfi.scene_score:file=scores.txt,nullsink;[p]pad=iw:ih+28:0:0:black,drawtext=fontfile=$FONT:text='%{pts\:hms}   f%{n}':x=8:y=h-21:fontsize=15:fontcolor=white[pv]"
run_proxy(){ # $1 = hw|sw
  if [ "$1" = hw ]; then VENC=(-c:v h264_videotoolbox -b:v 1800k); HW=(-hwaccel videotoolbox); else VENC=(-c:v libx264 -preset veryfast -crf 26); HW=(); fi
  if [ -n "$has_audio" ]; then
    "$FFMPEG" -hide_banner -nostdin -y -loglevel error "${HW[@]}" -i "$in" -filter_complex "$VF" -map "[pv]" "${VENC[@]}" -g 24 -an proxy.mp4 \
      -map 0:a:0 -ac 1 -ar 16000 -c:a pcm_s16le audio16k.wav 2> prep_err.log
  else
    "$FFMPEG" -hide_banner -nostdin -y -loglevel error "${HW[@]}" -i "$in" -filter_complex "$VF" -map "[pv]" "${VENC[@]}" -g 24 -an proxy.mp4 2> prep_err.log
  fi
}
run_proxy hw || { echo "videotoolbox failed, retrying in software" >&2; run_proxy sw; } || { echo "proxy build failed, see $d/prep_err.log" >&2; exit 1; }
if [ -z "$has_audio" ]; then   # silent edit: make a silent track so the rest of the pipeline still runs
  dur=$(grep '^duration=' info.txt | cut -d= -f2)
  "$FFMPEG" -hide_banner -nostdin -y -loglevel error -f lavfi -i anullsrc=r=16000:cl=mono -t "$dur" -c:a pcm_s16le audio16k.wav
  echo "no audio stream in source" > ebur128.log
else
  # -v verbose is REQUIRED: without it the ebur128 per-frame log lines are not printed (learned 2026-11-04)
  "$FFMPEG" -hide_banner -nostdin -v verbose -i "$in" -map 0:a:0 -af ebur128=framelog=verbose -f null - 2> ebur128.log
fi
echo ok > .prep_done
echo "prepped $(basename "$in") -> $d"
