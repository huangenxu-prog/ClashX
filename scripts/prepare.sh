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
python3 "$root/patches/apply-copy-import.py" "$dest"
python3 "$root/patches/apply-interface.py" "$dest"
python3 "$root/scripts/configure-ios.py" "$dest"
python3 "$root/scripts/verify-source.py" "$dest"
# Strip the audited, unused implementations from the materialized iOS tree.
# The pinned upstream remains unchanged; these files never enter XcodeGen.
python3 - "$dest" <<'PY'
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
base = root / "apple/ClashClient"
config = base / "Sources/ConfigUI"
kit = root / "apple/ClashClientKit/Sources/ClashClientKit"

def cut(source, first, last):
    start = source.index(first)
    end = source.index(last, start + len(first))
    return source[:start] + source[end:]

def change(path, old, new):
    source = path.read_text()
    assert source.count(old) == 1, f"Unexpected prune anchor: {path}: {old}"
    path.write_text(source.replace(old, new))

# Local backup/restore uses its existing real archive path. Remove the
# complete cloud-only state and implementations, not merely their UI rows.
backup = config / "BackupRestoreView.swift"
source = backup.read_text()
source = cut(source, "    @ObservedObject private var autoBackup", '    @AppStorage("backup.restore.scope"')
source = cut(source, "    @ViewBuilder\n    private var autoBackupFooter", "    private var restoreScope: BackupRestoreScope")
source = source.replace("        icloudBusy = true\n", "").replace("            defer { icloudBusy = false }\n", "")
assert not re.search(r"\b(?:ICloudBackupStore|ICloudAutoBackup|icloudBusy|icloudEntries|resolveICloud|autoBackup)\b", source)
assert "backup.local.export" in source and "backup.local.import" in source
backup.write_text(source)

removed = [
    config / "ICloudAutoBackup.swift",
    config / "ICloudBackup.swift",
    kit / "CloudKitBackupRecordSink.swift",
    kit / "CloudKitBackupRecordSource.swift",
]
for path in removed:
    path.unlink()
    print("REMOVED", path.relative_to(root))

# The old language selector is unreachable after appearance simplification.
appearance = config / "AppSettingsViews.swift"
source = appearance.read_text()
source = cut(source, "private enum AppearanceDoor:", "struct AppearanceSettingsView:")
source = cut(source, "    @State private var doorSelection: AppearanceDoor?", "    var body: some View")
source = cut(source, "        .clashDoorPresenter(", '        .clashPageTitle("Appearance")')
source = source[:source.index("private struct LanguageSelectionView:")].rstrip() + "\n"
assert "AppearanceDoor" not in source and "LanguageSelectionView" not in source
assert "appearance.theme" in source
appearance.write_text(source)

# Do not dispatch removed widget/control extension refreshes.
shell = base / "Sources/ClashClientApp.swift"
source = shell.read_text()
start = source.index("        WidgetCenter.shared.reloadAllTimelines()", source.index("private func publishVPNControlSnapshot"))
end = source.index("\n    }\n", start)
source = source[:start] + source[end:]
shell.write_text(source)

# Remove script scheduling from the subscription timer without altering
# subscription refresh itself. Keep the manually used runner for now.
change(base / "Sources/ConfigStore/BackgroundRefresh.swift",
       "request.earliestBeginDate = earliest(date, scriptsNextFire: ModuleAppScriptDriver.storedNextFire())",
       "request.earliestBeginDate = date")
print("PRUNE_OK: cloud implementations, language selector, widget/control refreshes and script scheduling")
PY

# Match the App Group used by the user's established sing-box #98 signing setup.
# Keep the ClashX bundle identifier unchanged. Both targets receive the same
# entitlement, and all ClashX files live below a dedicated subdirectory.
python3 - "$dest" <<'PY'
from pathlib import Path
import sys
import yaml

root = Path(sys.argv[1])
base = root / "apple/ClashClient"
group = "group.2V688SXB74.3oyGlI"
spec = base / "project.yml"
project = yaml.safe_load(spec.read_text())
assert project["settings"]["base"]["CLASH_APP_GROUP"] == "group.$(CLASH_BUNDLE_BASE)"
project["settings"]["base"]["CLASH_APP_GROUP"] = group
for target in ("ClashiOS", "ClashiOSExtension"):
    ent = project["targets"][target]["entitlements"]["properties"]
    assert ent["com.apple.security.application-groups"] == ["$(CLASH_APP_GROUP)"]
    assert ent["com.apple.developer.networking.networkextension"] == ["packet-tunnel-provider"]
spec.write_text(yaml.safe_dump(project, sort_keys=False, allow_unicode=True))

ids = base / "Shared/ClashAppIdentifiers.swift"
source = ids.read_text()
assert source.count('"group.com.huangenxu.clashx"') == 1
ids.write_text(source.replace('"group.com.huangenxu.clashx"', f'"{group}"'))
container = base / "Shared/ClashAppGroupContainer.swift"
source = container.read_text()
old = "#else\n        return root\n#endif"
new = '''#elseif os(iOS)
        // Use only a real, entitled App Group. Never impersonate shared
        // storage with an app-private sandbox.
        guard let root else { return nil }
        let directory = root.appendingPathComponent("ClashX", isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            // Verify actual write access, not merely a non-nil URL.
            let probe = directory.appendingPathComponent(".probe-" + UUID().uuidString)
            defer { try? FileManager.default.removeItem(at: probe) }
            try Data([0]).write(to: probe, options: .atomic)
            return directory
        } catch {
            NSLog("ClashX App Group write check failed: %@", error.localizedDescription)
            return nil
        }
#else
        return root
#endif'''
assert source.count(old) == 1
container.write_text(source.replace(old, new))

shell = base / "Sources/ClashClientApp.swift"
source = shell.read_text()
old = 'Text("App Group 不可用：当前签名未提供可访问的共享容器。VPN 扩展也需要该权限。")'
assert source.count(old) == 1
source = source.replace(old, r'Text("App Group 不可用：签名没有授予可写的共享容器。\n要求：\(ClashAppIdentifiers.appGroup)")')
shell.write_text(source)
assert group in ids.read_text()
assert 'appendingPathComponent("ClashX", isDirectory: true)' in container.read_text()
assert project["settings"]["base"]["CLASH_BUNDLE_BASE"] == "com.huangenxu.clashx"
print("APP_GROUP_OK: matching entitlement for app and tunnel; ClashX isolated file directory")
PY
if [[ "${1:-}" == --source-only ]]; then exit 0; fi
cd "$dest"
python3 scripts/bootstrap.py
xcodegen generate --spec apple/ClashClient/project.yml
