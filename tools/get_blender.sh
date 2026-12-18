#!/usr/bin/env bash
# CI: make ./blender-bin/blender usable (cache restore happens before this; download only if missing). Retries everything.
set -u
retry() { for i in 1 2 3 4 5; do "$@" && return 0; echo "attempt $i failed: $*"; sleep $((i * 15)); done; return 1; }
if [ ! -x blender-bin/blender ]; then
  rm -rf blender-bin blender.tar.xz
  retry curl -sSLf --connect-timeout 30 "$BLENDER_URL" -o blender.tar.xz || exit 1
  mkdir -p blender-bin && tar -xf blender.tar.xz -C blender-bin --strip-components=1 || exit 1
  rm -f blender.tar.xz
fi
retry sudo apt-get update -qq || true
retry sudo apt-get install -y -qq libxi6 libxkbcommon0 libsm6 libgl1 libegl1 libxrender1 libxxf86vm1 libxfixes3 || exit 1
./blender-bin/blender --version | head -1
