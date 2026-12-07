#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/.build/output"
id="$(xcrun simctl list devices available -j | python3 -c 'import sys,json; devices=json.load(sys.stdin)["devices"]; print(next(d["udid"] for runtime,items in sorted(devices.items(),reverse=True) if ".iOS-" in runtime for d in items if "iPhone" in d["name"]))')"
xcodebuild -project "$root/.build/Clash-Client/apple/ClashClient/ClashClient.xcodeproj" \
  -scheme ClashiOS -configuration Release -destination "id=$id" -derivedDataPath "$root/.build/simulator" \
  CODE_SIGNING_ALLOWED=NO build >"$out/simulator.log" 2>&1 || { tail -60 "$out/simulator.log"; exit 1; }
xcrun simctl bootstatus "$id" -b
xcrun simctl install "$id" "$root/.build/simulator/Build/Products/Release-iphonesimulator/Clash.app"
bundle=com.huangenxu.clashx
crash_start="$(mktemp)"
touch "$crash_start"
trap 'rm -f "$crash_start"' EXIT
check_alive() {
  local expected="$1"
  # Simulator processes are host processes. Check exact PID and executable,
  # not launchctl's implementation-dependent UIKit service label.
  ps -p "$expected" -o pid=,stat=,command= | awk -v pid="$expected" '$1 == pid && $2 !~ /^Z/ && $0 ~ /Clash\.app\/Clash([[:space:]]|$)/ {found=1} END {exit !found}'
}
for attempt in 1 2; do
  xcrun simctl terminate "$id" "$bundle" 2>/dev/null || true
  launched="$(xcrun simctl launch "$id" "$bundle" -AppleLanguages '(zh-Hans)')"
  echo "$launched"
  pid="$(printf '%s\n' "$launched" | awk -F ': ' '/com\.huangenxu\.clashx: [0-9]+$/ {print $2}')"
  [[ "$pid" =~ ^[0-9]+$ ]] || { echo "Unable to verify launched PID"; exit 1; }
  for interval in 1 2 3 4 5 6; do
    sleep 5
    if ! check_alive "$pid"; then
      echo "STARTUP_FAILURE: cold launch $attempt, PID $pid not verified"
      ps -p "$pid" -o pid=,stat=,command= || true
      xcrun simctl spawn "$id" launchctl list >"$out/simulator-launchctl.log" 2>&1 || true
      xcrun simctl spawn "$id" log show --last 2m --predicate 'process == "Clash"' --style compact >"$out/simulator-runtime.log" 2>&1 || true
      find "$HOME/Library/Logs/DiagnosticReports" -type f -newer "$crash_start" -name 'Clash*.ips' -exec cp {} "$out/" \; 2>/dev/null || true
      exit 1
    fi
  done
  echo "STARTUP_ALIVE: attempt $attempt PID $pid survived 30 seconds"
done
xcrun simctl io "$id" screenshot --display=1 "$out/Simulator-launch.png"
