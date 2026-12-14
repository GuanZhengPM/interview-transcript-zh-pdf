#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <input.html> <output.pdf>" >&2
  exit 1
fi

INPUT_HTML="$1"
OUTPUT_PDF="$2"

if [ ! -f "$INPUT_HTML" ]; then
  echo "Error: Input HTML not found: $INPUT_HTML" >&2
  exit 1
fi

detect_browser() {
  if [ -n "${CHROME_BIN:-}" ] && [ -x "${CHROME_BIN}" ]; then
    echo "${CHROME_BIN}"
    return 0
  fi

  local candidates=(
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    "/Applications/Chromium.app/Contents/MacOS/Chromium"
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
  )
  for bin in "${candidates[@]}"; do
    if [ -x "$bin" ]; then
      echo "$bin"
      return 0
    fi
  done

  for cmd in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge; do
    if command -v "$cmd" >/dev/null 2>&1; then
      command -v "$cmd"
      return 0
    fi
  done

  return 1
}

BROWSER_BIN="$(detect_browser || true)"
if [ -z "$BROWSER_BIN" ]; then
  echo "Error: No Chrome/Chromium browser found. Install Google Chrome or Chromium, or set CHROME_BIN." >&2
  exit 1
fi

ABS_INPUT="$(cd "$(dirname "$INPUT_HTML")" && pwd)/$(basename "$INPUT_HTML")"
mkdir -p "$(dirname "$OUTPUT_PDF")"
PROFILE_DIR="${TMPDIR:-/tmp}/chrome-pdf-profile-$$"
trap 'rm -rf "$PROFILE_DIR"' EXIT

"$BROWSER_BIN" \
  --headless=new \
  --disable-gpu \
  --no-sandbox \
  --user-data-dir="$PROFILE_DIR" \
  --no-pdf-header-footer \
  --print-to-pdf="$OUTPUT_PDF" \
  "file://${ABS_INPUT}"

ls -lh "$OUTPUT_PDF"
python3 - "$OUTPUT_PDF" <<'PY'
import re, sys
data = open(sys.argv[1], "rb").read()
pages = len(re.findall(rb"/Type\s*/Page\b", data))
print(f"Rendered PDF pages: {pages}")
PY
