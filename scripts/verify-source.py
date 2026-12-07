"""Verify materialized source/target contracts before paying the SDK build cost."""
import json
from pathlib import Path
import sys
import yaml

root = Path(sys.argv[1])
lock = json.loads((root / "Dependencies.lock.json").read_text())
for key, rev in {"kernel": "c00c820731bd5b39a1db77e064e0398fd0ff15fe",
                 "adapter": "9ba5c2724b68c753d57496c1036f4dfb1587e482"}.items():
    assert lock[key]["revision"] == rev
for tool in ("gomobile", "gobind"):
    assert lock[tool] == f"github.com/sagernet/gomobile/cmd/{tool}@v0.1.13"
base = root / "apple/ClashClient"
spec = yaml.safe_load((base / "project.yml").read_text())
targets = spec["targets"]
assert set(targets) == {"ClashiOS", "Clash", "ClashiOSExtension"}
app, ext = targets["ClashiOS"], targets["ClashiOSExtension"]
assert {d["target"] for d in app["dependencies"] if d.get("embed")} == {"Clash", "ClashiOSExtension"}
for target in (app, ext):
    ent = target["entitlements"]["properties"]
    assert ent["com.apple.security.application-groups"] == ["$(CLASH_APP_GROUP)"]
    assert ent["com.apple.developer.networking.networkextension"] == ["packet-tunnel-provider"]
assert spec["settings"]["base"]["CLASH_BUNDLE_BASE"] == "com.huangenxu.clashx"
assert spec["settings"]["base"]["CLASH_APP_GROUP"] == "group.$(CLASH_BUNDLE_BASE)"
assert ext["settings"]["base"]["PRODUCT_BUNDLE_IDENTIFIER"] == "$(CLASH_BUNDLE_BASE).extension"
config = base / "Sources/ConfigUI"
for filename in ("ProfileQuickAddCard", "AddProfileView", "ProfileEditView"):
    text = (config / (filename + ".swift")).read_text()
    assert ".fileImporter(" not in text and ".clashXFileImporter(" in text
assert "asCopy: true" in (config / "ClashXFileImporter.swift").read_text()
print("Pinned dependencies, iOS target graph, identifiers, entitlements and three YAML pickers verified")


# Sideload regression: never request CloudKit, but retain the VPN and app group.
assert not any(k.startswith(("com.apple.developer.icloud-", "com.apple.developer.ubiquity-"))
               for k in app["entitlements"]["properties"])
assert "NSUbiquitousContainers" not in app["info"]["properties"]
assert "#if os(iOS)\n        return false" in (config / "ICloudAutoBackup.swift").read_text()
shell = (base / "Sources/ClashClientApp.swift").read_text()
assert "ICloudAutoBackup.shared.start()" not in shell
assert "ModuleAppScriptDriver.shared.start()" in shell
assert "ModuleAppScriptDriver.shared.runMissedInBackground()" in shell
assert "ModuleAppScriptDriver.shared.tunnelStatusChanged(status)" in shell
assert "backup.local.export" in (config / "BackupRestoreView.swift").read_text()
assert "backup.local.import" in (config / "BackupRestoreView.swift").read_text()
assert 'AppIcon' == app["settings"]["base"]["ASSETCATALOG_COMPILER_APPICON_NAME"]
assert (base / "Assets.xcassets/AppIcon.appiconset/1024.png").is_file()
print("Sideload permissions, local backup, startup hooks and icon source verified")


# The approved design must remain a presentation overlay on the original
# runtime and configuration adapters. Reject accidental reintroduction of the
# experimental dashboard or its bespoke configuration import/save flow.
home_adapter = (config / "GoldenFlowHomeView.swift").read_text()
assert "ClashClientUI.ClashHomeView(" in home_adapter
assert "actions: sharedActions" in home_adapter
assert r".environment(\.clashTrafficFeed, trafficFeedOwner.feed)" in home_adapter
assert "trafficFeedOwner.update(Self.cardTraffic(traffic))" in home_adapter
assert "ClashXDashboard" not in home_adapter
assert not (config / "ClashXDashboard.swift").exists()
assert "importEditableYAML" not in (config / "ProfileQuickAddCard.swift").read_text()
assert "ProfileSourceEditorLoader(profile: current, model: profiles)" in shell
assert "ClashXMintPalette.selectedInk" in shell
for label in ("首页", "代理", "配置"):
    assert f'Label("{label}", systemImage:' in shell
for name in ("NetworkQualityModel.swift", "NetworkQualityView.swift", "STUNTestModel.swift", "STUNTestView.swift"):
    assert not (base / "Sources" / name).exists(), name
assert "NetworkQualityModel()" not in shell and "STUNTestModel()" not in shell
print("NATIVE_PRESENTATION_OK: native Home/actions/feed, native editor, three tabs and physically removed standalone test clients")
