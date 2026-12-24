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
rm -f "$OUT"/*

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

mapfile -t SO_LINKS < <(
  find "$ADDON_DIR" -maxdepth 1 -type l -name '*.so*' -printf '%f\n' | sort
)
if (( ${#SO_LINKS[@]} < 2 )); then
  echo "Expected the Kodi library symlinks, but found only: ${SO_LINKS[*]:-none}" >&2
  ls -la "$ADDON_DIR" >&2
  exit 1
fi

READELF="$TOOLCHAIN_DIR/bin/$TARGET_HOST-readelf"
if [[ ! -x "$READELF" ]]; then
  echo "Cross readelf not found: $READELF" >&2
  exit 1
fi

"$READELF" -d "$SO_FILE" | tee "$OUT/${ADDON}-${VERSION}.needed.txt"

{
  "$READELF" -h "$SO_FILE"
  "$READELF" -A "$SO_FILE"
  "$READELF" -V "$SO_FILE"
  "$READELF" -Ws "$SO_FILE"
} > "$OUT/${ADDON}-${VERSION}.elf.txt"

PACKAGE="$OUT/${ADDON}-${VERSION}-${KODI_VERSION}-webos.zip"
pushd "$GITHUB_WORKSPACE/stage/addons" >/dev/null
zip -r -y "$PACKAGE" "$ADDON"
popd >/dev/null

# Also produce a ZIP with regular files instead of symlinks for Kodi installers.
FLAT_PACKAGE="$OUT/${ADDON}-${VERSION}-${KODI_VERSION}-webos-no-symlinks.zip"
python3 - "$PACKAGE" "$FLAT_PACKAGE" <<'PYFLAT'
import pathlib
import posixpath
import stat
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as src, zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as dst:
    for entry in src.infolist():
        target = entry
        seen = set()
        while stat.S_ISLNK(target.external_attr >> 16):
            if target.filename in seen:
                raise RuntimeError("Symlink cycle: " + target.filename)
            seen.add(target.filename)
            link = src.read(target).decode("utf-8")
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(target.filename), link))
            if link.startswith("/") or resolved.split("/")[0] != entry.filename.split("/")[0]:
                raise RuntimeError("Unsafe symlink: " + link)
            target = src.getinfo(resolved)
        if target is not entry:
            if target.is_dir():
                raise RuntimeError("Unexpected directory symlink")
            entry.external_attr = target.external_attr
            entry.compress_type = zipfile.ZIP_DEFLATED
        dst.writestr(entry, src.read(target))
PYFLAT

# Verify that the installable ZIP really stores the .so links as Unix symlinks.
python3 - "$PACKAGE" "$ADDON" "${SO_LINKS[@]}" <<'PY'
import stat
import sys
import zipfile

package, addon, *links = sys.argv[1:]
with zipfile.ZipFile(package) as archive:
    for link in links:
        path = f"{addon}/{link}"
        info = archive.getinfo(path)
        mode = info.external_attr >> 16
        if not stat.S_ISLNK(mode):
            raise SystemExit(f"{path} is not stored as a symlink")
        target = archive.read(path).decode("utf-8")
        print(f"verified symlink: {path} -> {target}")
PY

{
  echo "Install this ZIP in Kodi:"
  basename "$PACKAGE"
  echo
  echo "Stored shared-library links:"
  for link in "${SO_LINKS[@]}"; do
    printf '%s -> %s\n' "$link" "$(readlink "$ADDON_DIR/$link")"
  done
} | tee "$OUT/${ADDON}-${VERSION}.package.txt"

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

find "$OUT" -maxdepth 1 -type f ! -name SHA256SUMS -print0 \
  | sort -z \
  | xargs -0 sha256sum \
  > "$OUT/SHA256SUMS"

ls -lah "$OUT"
