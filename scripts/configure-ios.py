"""Generate only the device app, its dynamic core wrapper and its packet tunnel."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import yaml

root = Path(sys.argv[1])
base = "com.huangenxu.clashx"
spec = root / "apple/ClashClient/project.yml"
project = yaml.safe_load(spec.read_text())
settings = project["settings"]["base"]
old = settings["CLASH_BUNDLE_BASE"]
settings.update(CLASH_BUNDLE_BASE=base, MARKETING_VERSION="1.0")
project["options"]["bundleIdPrefix"] = base
for path in ("apple/ClashClient/Shared/ClashAppIdentifiers.swift",
             "apple/ClashClientKit/Sources/ClashClientKit/ClashClientKitIdentifiers.swift"):
    path = root / path
    assert old in path.read_text()
    path.write_text(path.read_text().replace(old, base))
project["targets"] = {k: project["targets"][k] for k in ("ClashiOS", "Clash", "ClashiOSExtension")}
project["schemes"] = {"ClashiOS": project["schemes"]["ClashiOS"]}
project["packages"].pop("ClashMacClient")
app = project["targets"]["ClashiOS"]
app["dependencies"] = [d for d in app["dependencies"] if d.get("target") not in
                       ("ClashControlsExtension", "ClashShareExtension")]
info = app["info"]["properties"]
info["CFBundleDisplayName"] = "ClashX"
# The iOS sideload build does not request CloudKit / iCloud capabilities.
# Never instantiate CKContainer from the startup singleton on this build.
info.pop("NSUbiquitousContainers", None)
ent = app["entitlements"]["properties"]
for key in tuple(ent):
    if key.startswith(("com.apple.developer.icloud-", "com.apple.developer.ubiquity-")):
        del ent[key]

def replace_once(path, before, after):
    source = path.read_text()
    if source.count(before) != 1:
        raise ValueError(f"Unexpected startup patch anchor in {path}")
    path.write_text(source.replace(before, after))

backup = root / "apple/ClashClient/Sources/ConfigUI/ICloudAutoBackup.swift"
replace_once(backup,
    "    static var processHasICloudEntitlement: Bool {\n        #if os(macOS)",
    "    static var processHasICloudEntitlement: Bool {\n        #if os(iOS)\n        return false\n        #elseif os(macOS)")
replace_once(backup,
    "        isEnabled = defaults.bool(forKey: Self.keepUpToDateKey)",
    "        isEnabled = Self.processHasICloudEntitlement && defaults.bool(forKey: Self.keepUpToDateKey)")
replace_once(backup,
    "    func enable() async -> Outcome? {\n        isEnabled = true",
    '    func enable() async -> Outcome? {\n        guard Self.processHasICloudEntitlement else {\n            isEnabled = false\n            defaults.set(false, forKey: Self.keepUpToDateKey)\n            outcome = .failed("iCloud is not available in this build.")\n            return outcome\n        }\n        isEnabled = true')

# Also disable direct iCloud Documents access; local file export/import is untouched.
documents = root / "apple/ClashClient/Sources/ConfigUI/ICloudBackup.swift"
replace_once(documents,
    "    static func defaultContainer() -> ICloudBackupStore? {\n        guard let root = FileManager.default.url(forUbiquityContainerIdentifier: nil) else {\n            return nil\n        }\n        return ICloudBackupStore(documentsDir: root.appendingPathComponent(\"Documents\"))\n    }",
    "    static func defaultContainer() -> ICloudBackupStore? {\n        #if os(iOS)\n        return nil\n        #else\n        guard let root = FileManager.default.url(forUbiquityContainerIdentifier: nil) else {\n            return nil\n        }\n        return ICloudBackupStore(documentsDir: root.appendingPathComponent(\"Documents\"))\n        #endif\n    }")

# Replace upstream Icon Composer resource with the official sing-box iOS icon set.
# Pin the source revision and verify every downloaded asset by its Git blob SHA.
icon_revision = "09a1dae54b9650d4f50c02eb4573311f5b757e1e"
icon_files = {
    "Contents.json": "591fe42fc5df8f0da4702549e09c409b190850a2",
    "1024.png": "1413dd8be55d6b58b0ac5ec31ed8d9692dd6fa15",
    "1024-dark.png": "753e41d73ac56ab12f1f072d2f357833aaf8df7f",
    "1024-tinted.png": "fc06f912b6b691f1e8cd7418e6a0fad14472e269",
}
icon_dir = spec.parent / "Assets.xcassets/AppIcon.appiconset"
if icon_dir.exists():
    shutil.rmtree(icon_dir)
icon_dir.mkdir(parents=True)
for filename, expected_sha in icon_files.items():
    dest = icon_dir / filename
    url = f"https://raw.githubusercontent.com/SagerNet/sing-box-for-apple/{icon_revision}/SFI/Assets.xcassets/AppIcon.appiconset/{filename}"
    subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "90", url, "-o", str(dest)], check=True)
    data = dest.read_bytes()
    actual_sha = hashlib.sha1(f"blob {len(data)}".encode() + bytes([0]) + data).hexdigest()
    assert actual_sha == expected_sha, f"Unexpected sing-box icon asset: {filename}"

app["sources"] = [source for source in app["sources"]
    if not (isinstance(source, dict) and source.get("path") == "Resources/Branding/AppIcon/AppIcon.icon")]
app["settings"]["base"]["ASSETCATALOG_COMPILER_APPICON_NAME"] = "AppIcon"
print("ClashX sideload: iCloud disabled; official sing-box iOS icon assets verified")
spec.write_text(yaml.safe_dump(project, sort_keys=False, allow_unicode=True))
