"""Verify materialized source/target contracts before paying the SDK build cost."""
import json
from pathlib import Path
import sys
import yaml

root = Path(sys.argv[1])
lock = json.loads((root / "Dependencies.lock.json").read_text())
for key, rev in {"kernel": "4b7d5f53cff448f01cd5012b5e3f7eddc7d43e33",
                 "adapter": "09fbc0d7ec3a563758384fddef9c7cce94822b21"}.items():
    assert lock[key]["revision"] == rev
for tool in ("gomobile", "gobind"):
    assert lock[tool] == f"github.com/sagernet/gomobile/cmd/{tool}@v0.1.13"
base = root / "apple/ClashClient"
spec = yaml.safe_load((base / "project.yml").read_text())
targets = spec["targets"]
assert set(targets) == {"ClashiOS", "Clash", "ClashiOSExtension", "ClashControlsExtension", "ClashShareExtension"}
app, ext = targets["ClashiOS"], targets["ClashiOSExtension"]
assert {d["target"] for d in app["dependencies"] if d.get("embed")} == {"Clash", "ClashiOSExtension", "ClashControlsExtension", "ClashShareExtension"}
for name in ("ClashiOS", "ClashiOSExtension", "ClashControlsExtension", "ClashShareExtension"):
    ent = targets[name]["entitlements"]["properties"]
    assert ent["com.apple.security.application-groups"] == ["$(CLASH_APP_GROUP)"]
for target in (app, ext):
    assert target["entitlements"]["properties"]["com.apple.developer.networking.networkextension"] == ["packet-tunnel-provider"]
assert spec["settings"]["base"]["CLASH_BUNDLE_BASE"] == "com.huangenxu.clashx"
assert spec["settings"]["base"]["CLASH_APP_GROUP"] == "group.$(CLASH_BUNDLE_BASE)"
assert ext["settings"]["base"]["PRODUCT_BUNDLE_IDENTIFIER"] == "$(CLASH_BUNDLE_BASE).extension"
assert not any(k.startswith(("com.apple.developer.icloud-", "com.apple.developer.ubiquity-"))
               for k in app["entitlements"]["properties"])
assert "NSUbiquitousContainers" not in app["info"]["properties"]
assert app["settings"]["base"]["ASSETCATALOG_COMPILER_APPICON_NAME"] == "AppIcon"
assert (base / "Assets.xcassets/AppIcon.appiconset/1024.png").is_file()
# Fail closed on any unexpected edits to tracked upstream files.
import subprocess
changed = set(subprocess.check_output(["git", "-C", str(root), "diff", "--name-only", "HEAD"], text=True).splitlines())
allowed = {
    "apple/ClashClient/project.yml",
    "apple/ClashClient/Shared/ClashAppIdentifiers.swift",
    "apple/ClashClientKit/Sources/ClashClientKit/ClashClientKitIdentifiers.swift",
    "apple/ClashClient/Sources/ConfigUI/ICloudAutoBackup.swift",
    "apple/ClashClient/Sources/ConfigUI/ICloudBackup.swift",
}
assert all(path in allowed or path.startswith("apple/ClashClient/Assets.xcassets/AppIcon.appiconset/") for path in changed), changed
untracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard"], text=True).splitlines()
assert all(path.startswith("apple/ClashClient/Assets.xcassets/AppIcon.appiconset/") for path in untracked), untracked
print("NATIVE_BASELINE_OK: upstream UI, profile import, VPN, core and all iOS extensions unchanged; only explicitly permitted sideload/branding files differ")
