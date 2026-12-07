"""Verify the native iOS app and all three upstream extensions in the device archive."""
from pathlib import PurePosixPath
import plistlib
import sys
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as ipa:
    paths = list(map(PurePosixPath, ipa.namelist()))
    app, = [p.parent for p in paths if len(p.parts) == 3 and p.name == "Info.plist" and p.parent.suffix == ".app"]
    extensions = [p.parent for p in paths if p.name == "Info.plist" and p.parent.suffix == ".appex"]
    assert len(extensions) == 3
    ids = set()
    for bundle in [app, *extensions]:
        info = plistlib.loads(ipa.read(str(bundle / "Info.plist")))
        identifier = info["CFBundleIdentifier"]
        ids.add(identifier)
        assert info["CFBundleSupportedPlatforms"] == ["iPhoneOS"]
        assert ipa.getinfo(str(bundle / info["CFBundleExecutable"])).file_size > 0
        if bundle != app:
            assert bundle.parent == app / "PlugIns"
        if identifier == "com.huangenxu.clashx.extension":
            assert info["NSExtension"]["NSExtensionPointIdentifier"] == "com.apple.networkextension.packet-tunnel"
            assert info["NSExtension"]["NSExtensionPrincipalClass"].endswith(".PacketTunnelProvider")
    assert ids == {"com.huangenxu.clashx", "com.huangenxu.clashx.extension", "com.huangenxu.clashx.controls", "com.huangenxu.clashx.share"}
    assert ipa.getinfo(str(app / "Frameworks/Clash.framework/Clash")).file_size > 0
print("Native device IPA: app, packet tunnel, controls, share extension and core framework verified")
