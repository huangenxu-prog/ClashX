"""Check the actual archived device bundle rather than generated project settings."""
from pathlib import PurePosixPath
import plistlib
import sys
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as ipa:
    paths = list(map(PurePosixPath, ipa.namelist()))
    app, = [p.parent for p in paths if len(p.parts) == 3 and p.name == "Info.plist" and p.parent.suffix == ".app"]
    ext, = [p.parent for p in paths if p.name == "Info.plist" and p.parent.suffix == ".appex"]
    assert ext.parent == app / "PlugIns"
    for bundle, identifier in [(app, "com.huangenxu.clashx"), (ext, "com.huangenxu.clashx.extension")]:
        info = plistlib.loads(ipa.read(str(bundle / "Info.plist")))
        assert info["CFBundleIdentifier"] == identifier
        assert info["CFBundleSupportedPlatforms"] == ["iPhoneOS"]
        assert ipa.getinfo(str(bundle / info["CFBundleExecutable"])).file_size > 0
    assert info["NSExtension"]["NSExtensionPointIdentifier"] == "com.apple.networkextension.packet-tunnel"
    assert info["NSExtension"]["NSExtensionPrincipalClass"].endswith(".PacketTunnelProvider")
    assert ipa.getinfo(str(app / "Frameworks/Clash.framework/Clash")).file_size > 0
print("Device IPA payload, bundle identifiers, framework and Packet Tunnel verified")
