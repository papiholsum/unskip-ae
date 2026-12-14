#!/bin/bash
# Shared tool/path resolution for unskip-ae shell scripts.  Usage:  . "$(dirname "$0")/env.sh"
# Every value can be overridden from the environment.
_ue_self="${BASH_SOURCE[0]:-}"; [ -z "$_ue_self" ] && [ -n "${ZSH_VERSION:-}" ] && eval '_ue_self="${(%):-%x}"'
UNSKIP_AE_SKILL="${UNSKIP_AE_SKILL:-$(cd "$(dirname "${_ue_self:-$HOME/.claude/skills/unskip-ae/scripts/env.sh}")/.." && pwd)}"; unset _ue_self
UNSKIP_AE_HOME="${UNSKIP_AE_HOME:-$HOME/.cache/unskip-ae}"          # venv, whisper model, dashboard, project work
if [ -z "${FFMPEG:-}" ]; then
  for c in /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg "$(command -v ffmpeg 2>/dev/null)"; do
    [ -n "$c" ] && [ -x "$c" ] && FFMPEG="$c" && break
  done
fi
FFPROBE="${FFPROBE:-$(dirname "${FFMPEG:-/usr/bin/ffmpeg}")/ffprobe}"
WHISPER="${WHISPER:-$(command -v whisper-cli 2>/dev/null)}"
WHISPER_MODEL="${WHISPER_MODEL:-$UNSKIP_AE_HOME/models/ggml-large-v3-turbo-q5_0.bin}"
PY="${PY:-$UNSKIP_AE_HOME/venv/bin/python}"
MP="${MP:-$UNSKIP_AE_HOME/measure-venv/bin/python}"   # separate measurement env (measure.py): WhisperX, PANNs, SyncNet...
PP="${PP:-$UNSKIP_AE_HOME/people-venv/bin/python}"     # people pass env (people_pass.py): dlib + public-domain dlib models
FONT="${FONT:-/System/Library/Fonts/Menlo.ttc}"
# low priority on machines hardware_profile.py lists (MODEL_LIMITS): everything started from this shell inherits it
_ue_n="$(python3 -I "$UNSKIP_AE_SKILL/scripts/hardware_profile.py" nice 2>/dev/null)"; [ "${_ue_n:-0}" -gt 0 ] 2>/dev/null && renice "$_ue_n" $$ >/dev/null 2>&1; unset _ue_n
export UNSKIP_AE_SKILL UNSKIP_AE_HOME FFMPEG FFPROBE WHISPER WHISPER_MODEL PY MP PP FONT
