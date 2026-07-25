#!/usr/bin/env bash
set -euo pipefail

: "${GITHUB_WORKSPACE:?GITHUB_WORKSPACE is required}"
: "${KODI_DIR:?KODI_DIR is required}"
: "${TOOLCHAIN_DIR:?TOOLCHAIN_DIR is required}"
: "${TARGET_HOST:?TARGET_HOST is required}"
: "${ADDON:?ADDON is required}"

DEPS_PREFIX="$GITHUB_WORKSPACE/kodi-deps"
TARBALLS="$GITHUB_WORKSPACE/.cache/xbmc-tarballs"
STAGE="$GITHUB_WORKSPACE/stage"

mkdir -p "$DEPS_PREFIX" "$TARBALLS" "$STAGE" "$HOME/.cache/ccache"
export CCACHE_DIR="$HOME/.cache/ccache"
export CCACHE_MAXSIZE=2G

cd "$KODI_DIR/tools/depends"
./bootstrap
./configure \
  --prefix="$DEPS_PREFIX" \
  --host="$TARGET_HOST" \
  --with-toolchain="$TOOLCHAIN_DIR" \
  --with-tarballs="$TARBALLS" \
  --enable-debug=no

make -j"$(nproc)"

cd "$KODI_DIR"
make -C tools/depends/target/cmakebuildsys
make -j"$(nproc)" \
  -C tools/depends/target/binary-addons \
  PREFIX="$STAGE" \
  ADDONS="$ADDON"
