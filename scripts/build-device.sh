#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
src="$root/.build/Clash-Client"
out="$root/.build/output"
mkdir -p "$out" "$out/stage/Payload"
xcodebuild -project "$src/apple/ClashClient/ClashClient.xcodeproj" -scheme ClashiOS -configuration Release \
  -destination 'generic/platform=iOS' -derivedDataPath "$root/.build/device" \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO ARCHS=arm64 \
  CLASH_SOURCE_REVISION="$(git -C "$root" rev-parse HEAD)" build >"$out/device.log" 2>&1 || {
    tail -120 "$out/device.log"; exit 1;
}
app="$root/.build/device/Build/Products/Release-iphoneos/Clash.app"
ditto "$app" "$out/stage/Payload/Clash.app"
for binary in "$app/Clash" "$app/Frameworks/Clash.framework/Clash"; do lipo -verify_arch arm64 "$binary"; done
(cd "$out/stage" && ditto -c -k --keepParent Payload "$out/ClashX-1.0-unsigned.ipa")
python3 "$root/scripts/verify-ipa.py" "$out/ClashX-1.0-unsigned.ipa"
cp "$src/apple/ClashClient/ClashClient.entitlements" "$out/App.entitlements"
cp "$src/apple/ClashClient/Extension/Extension.entitlements" "$out/Tunnel.entitlements"
cp "$src/apple/ClashClient/ControlsExtension/ControlsExtension.entitlements" "$out/Controls.entitlements"
cp "$src/apple/ClashClient/ShareExtension/ShareExtension.entitlements" "$out/Share.entitlements"
