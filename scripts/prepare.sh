#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/.build/Clash-Client"
REV=e65b6f4d254133ca360520683771337505892ee8
if [[ -e "$DEST" ]]; then
  echo "Preparation requires a fresh checkout: $DEST" >&2
  exit 1
fi
mkdir -p "$DEST"
git -C "$DEST" init
git -C "$DEST" remote add origin https://github.com/ProjectClash/Clash-Client.git
git -C "$DEST" fetch --depth 1 origin "$REV"
git -C "$DEST" checkout --detach FETCH_HEAD
test "$(git -C "$DEST" rev-parse HEAD)" = "$REV"
python3 "$ROOT/patches/apply-copy-import.py" "$DEST"
cd "$DEST"
python3 -m venv .build/python-env
source .build/python-env/bin/activate
python3 -m pip install PyYAML
python3 scripts/bootstrap.py
python3 scripts/configure.py --bundle-base com.huangenxu.clashx
