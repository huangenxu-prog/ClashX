"""Generate only the device app, its dynamic core wrapper and its packet tunnel."""
from pathlib import Path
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
# Keep optional iCloud backup functional for provisioning profiles with iCloud.
containers = info["NSUbiquitousContainers"]
containers["iCloud." + base] = containers.pop("iCloud." + old)
spec.write_text(yaml.safe_dump(project, sort_keys=False, allow_unicode=True))
