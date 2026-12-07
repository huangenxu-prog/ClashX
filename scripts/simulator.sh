#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/.build/output"
id="$(xcrun simctl list devices available -j | python3 -c 'import sys,json; devices=json.load(sys.stdin)["devices"]; print(next(d["udid"] for runtime,items in sorted(devices.items(),reverse=True) if ".iOS-" in runtime for d in items if "iPhone" in d["name"]))')"
xcodebuild -project "$root/.build/Clash-Client/apple/ClashClient/ClashClient.xcodeproj" \
  -scheme ClashiOS -configuration Debug -destination "id=$id" -derivedDataPath "$root/.build/simulator" \
  CODE_SIGNING_ALLOWED=NO build >"$out/simulator.log" 2>&1 || { tail -60 "$out/simulator.log"; exit 1; }
xcrun simctl bootstatus "$id" -b
xcrun simctl install "$id" "$root/.build/simulator/Build/Products/Debug-iphonesimulator/Clash.app"
xcrun simctl launch "$id" com.huangenxu.clashx -AppleLanguages '(zh-Hans)'
sleep 6
xcrun simctl io "$id" screenshot --display=1 "$out/Simulator-launch.png"
