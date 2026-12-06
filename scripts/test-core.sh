#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$1/bind/clash"
test "$(git rev-parse HEAD)" = c00c820731bd5b39a1db77e064e0398fd0ff15fe
overlay="$(mktemp)"
trap 'rm -f "$overlay"' EXIT
python3 - "$root" "$overlay" <<'PY'
import json, pathlib, sys
test = pathlib.Path(sys.argv[1]) / "tests/clashx_ws_test.go"
pathlib.Path(sys.argv[2]).write_text(json.dumps({"Replace": {str(pathlib.Path.cwd()/test.name): str(test)}}))
PY
go test -p 4 -overlay "$overlay" -count=1 -v -run '^Test(ClashXShadowsocksWebSocket|Controlled(Reality|Trojan|Hysteria2|Shadowsocks)Interop|CheckConfigUsesIOSPreflightWithoutStartingCore|CommandSchemaCompatibility|TrafficSaysWhetherItsRateIsCurrent)$' .
go test -p 4 -count=1 -v github.com/ProjectClash/Clash/adapter/outboundgroup
