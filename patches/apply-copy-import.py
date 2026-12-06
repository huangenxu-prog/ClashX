"""Route all full YAML profile pickers through the iOS copy-mode picker."""
from pathlib import Path
from shutil import copyfile
import sys

base = Path(sys.argv[1]) / "apple/ClashClient/Sources/ConfigUI"
for name in ("AddProfileView", "ProfileQuickAddCard", "ProfileEditView"):
    path = base / (name + ".swift")
    source = path.read_text()
    if source.count(".fileImporter(") != 1 or "allowsMultipleSelection: false" not in source:
        raise SystemExit(f"Unexpected picker in {path}")
    path.write_text(source.replace(".fileImporter(", ".clashXFileImporter("))
copyfile(Path(__file__).resolve().parents[1] / "overlay/ClashXFileImporter.swift",
         base / "ClashXFileImporter.swift")
