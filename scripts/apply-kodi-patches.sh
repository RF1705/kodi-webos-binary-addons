#!/usr/bin/env bash
set -euo pipefail

KODI_DIR=${1:?Usage: apply-kodi-patches.sh /path/to/kodi}

# The unofficial webOS SDK's assert.h does not expose the C11 convenience
# macro static_assert. Keep the workaround restricted to C builds.
LIBXKB_MAKEFILE="$KODI_DIR/tools/depends/target/libxkbcommon/Makefile"
FFMPEG_CMAKE="$KODI_DIR/tools/depends/target/ffmpeg/CMakeLists.txt"

python3 - "$LIBXKB_MAKEFILE" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
needle = "-Dxkb-config-root=/usr/share/X11/xkb"
flag = "-Dc_args=-Dstatic_assert=_Static_assert"
if flag not in text:
    if needle not in text:
        raise SystemExit(f"Expected marker not found in {path}")
    text = text.replace(needle, needle + " \\\n                " + flag, 1)
    path.write_text(text)
PY

python3 - "$FFMPEG_CMAKE" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
line = 'set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -Dstatic_assert=_Static_assert")'
if line not in text:
    marker = "project(ffmpeg)\n"
    if marker not in text:
        raise SystemExit(f"Expected marker not found in {path}")
    text = text.replace(marker, marker + line + "\n", 1)
    path.write_text(text)
PY

git -C "$KODI_DIR" diff --check
git -C "$KODI_DIR" diff -- \
  tools/depends/target/libxkbcommon/Makefile \
  tools/depends/target/ffmpeg/CMakeLists.txt
