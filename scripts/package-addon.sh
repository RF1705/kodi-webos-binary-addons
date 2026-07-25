#!/usr/bin/env bash
set -euo pipefail

: "${GITHUB_WORKSPACE:?GITHUB_WORKSPACE is required}"
: "${ADDON:?ADDON is required}"
: "${KODI_COMMIT:?KODI_COMMIT is required}"
: "${KODI_VERSION:?KODI_VERSION is required}"
: "${ADDON_API:?ADDON_API is required}"
: "${TOOLCHAIN_RELEASE:?TOOLCHAIN_RELEASE is required}"
: "${TARGET_HOST:?TARGET_HOST is required}"
: "${TOOLCHAIN_DIR:?TOOLCHAIN_DIR is required}"

ADDON_DIR="$GITHUB_WORKSPACE/stage/addons/$ADDON"
OUT="$GITHUB_WORKSPACE/dist"
mkdir -p "$OUT"

if [[ ! -f "$ADDON_DIR/addon.xml" ]]; then
  echo "Missing $ADDON_DIR/addon.xml" >&2
  exit 1
fi

VERSION=$(python3 - "$ADDON_DIR/addon.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET
print(ET.parse(sys.argv[1]).getroot().attrib["version"])
PY
)

SO_FILE=$(find "$ADDON_DIR" -maxdepth 1 -type f -name '*.so.*' | sort -V | tail -n1)
if [[ -z "$SO_FILE" ]]; then
  echo "No shared object found in $ADDON_DIR" >&2
  exit 1
fi

READELF="$TOOLCHAIN_DIR/bin/$TARGET_HOST-readelf"
if [[ ! -x "$READELF" ]]; then
  echo "Cross readelf not found" >&2
  exit 1
fi

"$READELF" -d "$SO_FILE" | tee "$OUT/${ADDON}-${VERSION}.needed.txt"

pushd "$GITHUB_WORKSPACE/stage/addons" >/dev/null
zip -r -y "$OUT/${ADDON}-${VERSION}-${KODI_VERSION}-webos.zip" "$ADDON"
popd >/dev/null

python3 - "$OUT/${ADDON}-${VERSION}.provenance.json" <<PY
import json
import os
import sys
from pathlib import Path

output = Path(sys.argv[1])
data = {
    "addon": os.environ["ADDON"],
    "addonVersion": "$VERSION",
    "addonApi": os.environ["ADDON_API"],
    "kodiVersion": os.environ["KODI_VERSION"],
    "kodiCommit": os.environ["KODI_COMMIT"],
    "toolchainRelease": os.environ["TOOLCHAIN_RELEASE"],
    "target": os.environ["TARGET_HOST"],
    "githubRepository": os.environ.get("GITHUB_REPOSITORY"),
    "githubRunId": os.environ.get("GITHUB_RUN_ID"),
    "githubSha": os.environ.get("GITHUB_SHA"),
}
output.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
PY

sha256sum "$OUT"/* > "$OUT/SHA256SUMS"
ls -lah "$OUT"
