#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
VENV_DIR="${SKILL_DIR}/.venv"

pick_python() {
  for py in python3.12 python3.11 python3.10 python3; do
    if command -v "$py" >/dev/null 2>&1; then
      command -v "$py"
      return 0
    fi
  done
  return 1
}

PYTHON_BIN="$(pick_python || true)"
if [ -z "$PYTHON_BIN" ]; then
  echo "Error: Python 3.10+ is required." >&2
  exit 1
fi

echo "[setup] Using Python: $PYTHON_BIN ($("$PYTHON_BIN" --version))"
"$PYTHON_BIN" -m venv "$VENV_DIR"
"${VENV_DIR}/bin/pip" install --upgrade pip -q

OS="$(uname -s)"
ARCH="$(uname -m)"

if [ "$OS" = "Darwin" ] && [ "$ARCH" = "arm64" ]; then
  echo "[setup] Detected Apple Silicon macOS -> installing mlx-whisper + imageio-ffmpeg"
  "${VENV_DIR}/bin/pip" install -q mlx-whisper imageio-ffmpeg
  FFMPEG_BIN="$("${VENV_DIR}/bin/python" -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
  ln -sf "$FFMPEG_BIN" "${VENV_DIR}/bin/ffmpeg"
  echo "[setup] Linked bundled ffmpeg -> ${VENV_DIR}/bin/ffmpeg"
else
  echo "[setup] Detected ${OS}/${ARCH} -> installing faster-whisper"
  "${VENV_DIR}/bin/pip" install -q faster-whisper
fi

echo "[setup] Done! Run local ASR with:"
echo "  ${VENV_DIR}/bin/python ${SKILL_DIR}/scripts/transcribe_local.py <audio> -o <out.txt> --hotwords \"Term1, Term2\""
