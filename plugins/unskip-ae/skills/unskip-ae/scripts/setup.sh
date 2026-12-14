#!/bin/bash
# unskip-ae toolchain check / setup.  Idempotent.
#   setup.sh --check              report only (fast, no network)
#   setup.sh                      create the Python venv and fetch the whisper model if missing
#   setup.sh --model-from FILE    copy an existing ggml model instead of downloading (~550 MB)
#   setup.sh --measure            also build the measurement env (measure.py; ~6 GB with models: needs uv, Python 3.11)
#   setup.sh --people             build the people-pass env (dlib-bin wheel + 3 public-domain dlib models, ~35 MB; needs uv)
# Never installs Homebrew packages itself: it prints the brew command instead.
. "$(dirname "$0")/env.sh"
CHECK=0; MODEL_FROM=""; MEASURE=0; PEOPLE=0
while [ $# -gt 0 ]; do case "$1" in --check) CHECK=1;; --measure) MEASURE=1;; --people) PEOPLE=1;; --model-from) MODEL_FROM="$2"; shift;; esac; shift; done
ok(){ printf '  %-14s ok    %s\n' "$1" "$2"; }; bad(){ printf '  %-14s MISSING  %s\n' "$1" "$2"; MISSING=1; }
MISSING=0
echo "unskip-ae toolchain   (UNSKIP_AE_HOME=$UNSKIP_AE_HOME)"
if [ -n "${FFMPEG:-}" ] && [ -x "$FFMPEG" ]; then
  if "$FFMPEG" -hide_banner -filters 2>/dev/null | grep -q ' drawtext '; then ok ffmpeg "$FFMPEG"; else bad ffmpeg "$FFMPEG lacks drawtext (needed for proxy timecode bars): brew install ffmpeg-full"; fi
else bad ffmpeg "brew install ffmpeg-full"; fi
[ -x "$FFPROBE" ] && ok ffprobe "$FFPROBE" || bad ffprobe "comes with ffmpeg"
[ -n "$WHISPER" ] && [ -x "$WHISPER" ] && ok whisper-cli "$WHISPER" || bad whisper-cli "brew install whisper-cpp"
command -v pdftotext >/dev/null && ok pdftotext "$(command -v pdftotext)" || bad pdftotext "brew install poppler (only to re-extract the playbook PDF)"
command -v sips >/dev/null && ok sips "DNG -> TIFF/JPEG converter" || bad sips "macOS built-in"
[ -f "$FONT" ] && ok font "$FONT" || bad font "$FONT"
if [ -s "$WHISPER_MODEL" ]; then ok model "$WHISPER_MODEL ($(du -h "$WHISPER_MODEL" | cut -f1))"
elif [ $CHECK = 1 ]; then bad model "$WHISPER_MODEL (run setup.sh without --check)"
else
  mkdir -p "$(dirname "$WHISPER_MODEL")"
  if [ -n "$MODEL_FROM" ] && [ -s "$MODEL_FROM" ]; then cp "$MODEL_FROM" "$WHISPER_MODEL" && ok model "copied from $MODEL_FROM"
  else echo "  downloading whisper large-v3-turbo q5_0 (~550 MB)…"
    curl -L --fail -s -S -o "$WHISPER_MODEL.part" "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin" && mv "$WHISPER_MODEL.part" "$WHISPER_MODEL" && ok model "downloaded" || bad model "download failed"
  fi
fi
if [ -x "$PY" ] && "$PY" -I -c "import numpy, PIL" 2>/dev/null; then ok venv "$PY ($("$PY" -I -c 'import numpy,PIL;print("numpy",numpy.__version__,"pillow",PIL.__version__)'))"
elif [ $CHECK = 1 ]; then bad venv "$PY (run setup.sh without --check)"
else
  BASEPY=""; for c in /opt/homebrew/opt/python@3.14/bin/python3.14 /opt/homebrew/bin/python3 "$(command -v python3)"; do [ -x "$c" ] && BASEPY="$c" && break; done
  mkdir -p "$UNSKIP_AE_HOME" && "$BASEPY" -m venv "$UNSKIP_AE_HOME/venv" && "$UNSKIP_AE_HOME/venv/bin/pip" install -q --disable-pip-version-check numpy pillow && ok venv "created with $BASEPY" || bad venv "venv creation failed"
fi
# measurement env: optional (only measure.py needs it); reported, never counted as MISSING
SN="$UNSKIP_AE_HOME/tools/syncnet_python"; PN="$UNSKIP_AE_HOME/models/panns"
if [ $MEASURE = 1 ] && [ $CHECK = 0 ]; then
  uv venv --python 3.11 "$UNSKIP_AE_HOME/measure-venv" >/dev/null && VIRTUAL_ENV="$UNSKIP_AE_HOME/measure-venv" uv pip install -q whisperx panns_inference librosa pyloudnorm scenedetect opencv-python-headless python_speech_features scipy
  [ -d "$SN" ] || git clone -q --depth 1 https://github.com/joonson/syncnet_python.git "$SN"
  mkdir -p "$SN/data" "$SN/detectors/s3fd/weights" "$PN"
  [ -s "$SN/data/syncnet_v2.model" ] || curl -fsSL https://www.robots.ox.ac.uk/~vgg/software/lipsync/data/syncnet_v2.model -o "$SN/data/syncnet_v2.model"
  [ -s "$SN/detectors/s3fd/weights/sfd_face.pth" ] || curl -fsSL https://www.robots.ox.ac.uk/~vgg/software/lipsync/data/sfd_face.pth -o "$SN/detectors/s3fd/weights/sfd_face.pth"
  [ -s "$PN/class_labels_indices.csv" ] || curl -fsSL https://raw.githubusercontent.com/qiuqiangkong/audioset_tagging_cnn/master/metadata/class_labels_indices.csv -o "$PN/class_labels_indices.csv"
  [ -s "$PN/Cnn14_mAP=0.431.pth" ] || curl -fsSL "https://zenodo.org/record/3987831/files/Cnn14_mAP%3D0.431.pth?download=1" -o "$PN/Cnn14_mAP=0.431.pth"
  [ -e "$HOME/panns_data" ] || ln -s "$PN" "$HOME/panns_data"   # panns_inference only looks in ~/panns_data
fi
if [ -x "$MP" ] && "$MP" -I -c "import whisperx, panns_inference, librosa, pyloudnorm, scenedetect, cv2" 2>/dev/null && [ -s "$SN/data/syncnet_v2.model" ] && [ -s "$PN/Cnn14_mAP=0.431.pth" ]; then
  ok measure-env "$MP (+ SyncNet, PANNs Cnn14); self-test: \$MP -I measure.py selftest"
else printf '  %-14s absent   optional: setup.sh --measure (measure.py needs it)\n' measure-env; fi
# people-pass env: on by default (people-pass.md), so it counts as MISSING when absent.  Never the 68-point model (no commercial use).
DM="$UNSKIP_AE_HOME/models/dlib"
if [ $PEOPLE = 1 ] && [ $CHECK = 0 ]; then
  uv venv -q --python 3.11 "$UNSKIP_AE_HOME/people-venv" && VIRTUAL_ENV="$UNSKIP_AE_HOME/people-venv" uv pip install -q dlib-bin numpy pillow
  mkdir -p "$DM"
  for m in dlib_face_recognition_resnet_model_v1 shape_predictor_5_face_landmarks mmod_human_face_detector; do
    [ -s "$DM/$m.dat" ] || { curl -fsSL "http://dlib.net/files/$m.dat.bz2" -o "$DM/$m.dat.bz2" && bunzip2 -f "$DM/$m.dat.bz2"; }
  done
fi
if [ -x "$PP" ] && "$PP" -I "$(dirname "$0")/people_pass.py" selftest >/dev/null 2>&1; then ok people-env "$PP (dlib, 3 models; selftest ok)"
else bad people-env "setup.sh --people (people pass is on by default)"; fi
[ $MISSING = 0 ] && echo "ready" || { echo "some tools missing (see above)"; exit 1; }
