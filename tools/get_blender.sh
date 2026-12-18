#!/usr/bin/env bash
# CI: make ./blender-bin/blender usable without depending on download.blender.org (it sometimes 403s GitHub runners).
# Sources, in order: this repo's "tools" release (inside GitHub's network), then blender.org and official mirrors.
# Every download is checked against Blender's published SHA-256 before it is used.
set -u
FILE=blender-5.2.0-linux-x64.tar.xz
SHA=96f6c181a30f4950607839dc84d42a354b250d8a0231b098b59b7bc69c351c48
SOURCES=(
  "https://github.com/${GITHUB_REPOSITORY}/releases/download/tools/$FILE"
  "https://download.blender.org/release/Blender5.2/$FILE"
  "https://mirrors.ocf.berkeley.edu/blender/release/Blender5.2/$FILE"
  "https://ftp.halifax.rwth-aachen.de/blender/release/Blender5.2/$FILE"
  "https://ftp.nluug.nl/pub/graphics/blender/release/Blender5.2/$FILE"
  "https://mirror.clarkson.edu/blender/release/Blender5.2/$FILE"
)
retry() { for i in 1 2 3 4 5; do "$@" && return 0; echo "attempt $i failed: $*"; sleep $((i * 15)); done; return 1; }

fetch() {
  for round in 1 2 3; do
    for url in "${SOURCES[@]}"; do
      echo "downloading $url"
      rm -f "$FILE"
      if curl -sSLf --retry 2 --connect-timeout 30 -A "Mozilla/5.0 (X11; Linux x86_64)" "$url" -o "$FILE" \
         && echo "$SHA  $FILE" | sha256sum -c --quiet -; then
        echo "got Blender from $url"
        return 0
      fi
      echo "  failed or checksum mismatch"
    done
    sleep $((round * 30))
  done
  return 1
}

if [ ! -x blender-bin/blender ]; then
  rm -rf blender-bin
  fetch || { echo "could not get Blender from any source"; exit 1; }
  mkdir -p blender-bin && tar -xf "$FILE" -C blender-bin --strip-components=1 || exit 1
  # keep a copy in the repo's "tools" release so later runs never need blender.org (best effort)
  if [ -n "${GITHUB_TOKEN:-}" ] && ! curl -sfIL -o /dev/null "${SOURCES[0]}"; then
    python3 tools/tools_release.py "$FILE" || echo "tools release upload skipped"
  fi
  rm -f "$FILE"
fi
retry sudo apt-get update -qq || true
retry sudo apt-get install -y -qq libxi6 libxkbcommon0 libsm6 libgl1 libegl1 libxrender1 libxxf86vm1 libxfixes3 || exit 1
./blender-bin/blender --version | head -1
