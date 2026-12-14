#!/bin/bash
# Transcribe analysis packs with whisper.cpp (large-v3-turbo q5_0), the settings used for the 2026-11-04 study.
#   transcribe.sh <workdir> [<workdir>...]        (LANG_CODE=en by default; set LANG_CODE=auto to detect)
# Reads <workdir>/audio16k.wav, writes transcript.json + transcript.srt + whisper.log.
# Run packs one at a time: whisper already uses every core.  -mc 0 (no context carry-over) curbs repetition loops.
set -u
. "$(dirname "$0")/env.sh"
[ -s "$WHISPER_MODEL" ] || { echo "whisper model missing: run scripts/setup.sh" >&2; exit 1; }
for d in "$@"; do
  [ -s "$d/audio16k.wav" ] || { echo "skip $d (no audio16k.wav; run prep_reference.sh first)"; continue; }
  "$WHISPER" -m "$WHISPER_MODEL" -f "$d/audio16k.wav" -l "${LANG_CODE:-en}" -t "${THREADS:-8}" -mc 0 -oj -osrt -of "$d/transcript" > "$d/whisper.log" 2>&1
  echo "$(basename "$d"): exit=$? segments=$(grep -c '"text"' "$d/transcript.json" 2>/dev/null)"
done
