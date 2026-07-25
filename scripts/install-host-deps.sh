#!/usr/bin/env bash
set -euo pipefail

sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  ca-certificates git build-essential autoconf automake autopoint \
  libtool pkg-config cmake ninja-build curl wget unzip zip \
  xz-utils bzip2 patch python3 python3-setuptools gettext \
  gawk gperf nasm yasm ccache rsync file texinfo \
  libssl-dev zlib1g-dev libcurl4-openssl-dev flex xsltproc \
  default-jre-headless nodejs npm

sudo npm install -g @webos-tools/cli

java -version
node --version
npm --version
ares-package --version || ares-package --help >/dev/null
