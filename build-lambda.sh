#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p build
staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT

uv export --locked --no-dev --no-hashes --output-file "$staging/requirements.txt" >/dev/null
uv pip install --target "$staging/package" --python-version 3.12 \
  --python-platform aarch64-manylinux_2_28 --only-binary :all: -r "$staging/requirements.txt"
cp -R shiftproof "$staging/package/"
archive="$(pwd)/build/shiftproof.zip"
(
  cd "$staging/package"
  zip -q -r "$staging/shiftproof.zip" . -x '*/__pycache__/*' '*.pyc'
)
mv "$staging/shiftproof.zip" "$archive"
echo "$archive"
