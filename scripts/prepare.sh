#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dest="$root/.build/Clash-Client"
rev=e65b6f4d254133ca360520683771337505892ee8
if [[ -e "$dest" ]]; then echo "Use a clean build directory: $dest" >&2; exit 1; fi
mkdir -p "$dest"
git -C "$dest" init -q
git -C "$dest" fetch -q --depth=1 https://github.com/ProjectClash/Clash-Client.git "$rev"
git -C "$dest" checkout -q --detach FETCH_HEAD
test "$(git -C "$dest" rev-parse HEAD)" = "$rev"
# Build a clean native baseline. No interface, importer, feature pruning,
# shared sing-box storage or previous experimental runtime patches.
python3 "$root/scripts/configure-ios.py" "$dest"
python3 "$root/scripts/verify-source.py" "$dest"
if [[ "${1:-}" == --source-only ]]; then exit 0; fi
cd "$dest"
python3 scripts/bootstrap.py
xcodegen generate --spec apple/ClashClient/project.yml
