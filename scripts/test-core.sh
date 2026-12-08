#!/usr/bin/env bash
set -euo pipefail
cd "$1/bind/clash"
test "$(git rev-parse HEAD)" = 4b7d5f53cff448f01cd5012b5e3f7eddc7d43e33
# Use the historical kernel's own tests, not an overlay tied to a newer SDK.
go test -p 4 -count=1 -v -run '^TestControlledRealityInterop$' .
go test -p 4 -count=1 -v github.com/ProjectClash/Clash/adapter/outboundgroup
