#!/usr/bin/env bash
set -euo pipefail

: "${KODI_DIR:?}"
: "${GITHUB_WORKSPACE:?}"
: "${ADDON:?}"
: "${KODI_COMMIT:?}"

# Reuse the proven dependency and binary-add-on build.
bash "$GITHUB_WORKSPACE/scripts/build-addon.sh"
addon_dir="$GITHUB_WORKSPACE/stage/addons/$ADDON"
test -f "$addon_dir/addon.xml"
find "$addon_dir" -maxdepth 1 -type f -name '*.so*' -print | grep -q .

# Compile Kodi itself. Limit concurrency to avoid the memory spikes from C++ linking.
jobs=$(nproc)
if (( jobs > 3 )); then jobs=3; fi
make -C "$KODI_DIR/build" -j"$jobs"

# The upstream webOS bundle target installs this directory into the IPK.
mkdir -p "$KODI_DIR/build/addons/$ADDON"
cp -a "$addon_dir/." "$KODI_DIR/build/addons/$ADDON/"
make -C "$KODI_DIR/build" -j2 ipk

out="$GITHUB_WORKSPACE/dist-kodi-pjtr"
mkdir -p "$out"
mapfile -t packages < <(find "$KODI_DIR/build" -maxdepth 1 -type f -name '*.ipk')
if (( ${#packages[@]} != 1 )); then
  printf 'Expected one IPK, got %s\n' "${#packages[@]}" >&2
  exit 1
fi
package="$out/org.xbmc.kodi-webos-22.0-rc2-legacy-starfish-v2.ipk"
cp "${packages[0]}" "$package"

# Check the actual package, not just the staging tree.
python3 "$GITHUB_WORKSPACE/scripts/verify-pjtr-ipk.py" "$package"
git -C "$KODI_DIR" diff --check
git -C "$KODI_DIR" diff > "$out/kodi-source.patch"
printf 'Kodi commit: %s\nBuild commit: %s\nToolchain: %s\n' \
  "$KODI_COMMIT" "${GITHUB_SHA:-unknown}" "${TOOLCHAIN_RELEASE:-unknown}" > "$out/provenance.txt"
(cd "$out" && sha256sum ./*.ipk ./kodi-source.patch ./provenance.txt > SHA256SUMS)
ls -lh "$out"
