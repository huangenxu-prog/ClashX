# ClashX for iPhone

Native SwiftUI frontend over ProjectClash's VPNController, command client and Packet Tunnel. The repository contains the source overlays and transformations applied to the public upstream revisions. It does not include subscriptions, signed binaries or provisioning profiles.

## Reproduce a device build

Use the GitHub Actions **ClashX iOS** workflow on main, or use a clean checkout on a Mac with Xcode 27+, the Apple SDKs required by the upstream five-slice SDK build, Go 1.26.11, XcodeGen 2.44.1 and Python 3 with PyYAML 6.0.3. The workflow verifies the XcodeGen archive checksum and prints the actual SDK and compiler versions. Runner availability reference: https://github.com/actions/runner-images/issues/15397

1. Run `bash scripts/prepare.sh`. It fetches the client, applies patches, selects the three iOS targets, verifies identifier and entitlement wiring, builds the pinned SDK/adapter and generates the project.
2. Run `bash scripts/test-core.sh "$PWD/.build/Clash-Client/.build/dependencies/kernel"` for isolated configuration, protocol, traffic and outbound group tests. The extra WebSocket test is applied through a Go build overlay. It generates a disposable key and exchanges actual HTTP traffic via an SS WebSocket endpoint on loopback, without TLS or mux.
3. Run `bash scripts/build-device.sh`. The verified device archive is `.build/output/ClashX-1.0-unsigned.ipa`. The CI artifact also includes signing entitlement templates. Device compiler output is in `device.log`.
4. Run `bash scripts/simulator.sh` for a simulator build and screenshot. Inspect the screenshot before drawing conclusions about appearance. A simulator launch cannot verify a device tunnel.
5. For source-only verification on Linux use `bash scripts/prepare.sh --source-only` in a clean checkout. To retry without discarding your previous products, move the existing .build/Clash-Client directory aside first.

## Integration and provenance

| Component | Source |
| --- | --- |
| Apple client | ProjectClash/Clash-Client e65b6f4d254133ca360520683771337505892ee8 |
| Kernel | ProjectClash/Clash c00c820731bd5b39a1db77e064e0398fd0ff15fe |
| Adapter | ProjectClash/Clash-Adapter 9ba5c2724b68c753d57496c1036f4dfb1587e482 |
| gomobile / gobind | sagernet v0.1.13 per Dependencies.lock.json |
| Reference builder | huangenxu-prog/shallow-ios-cloud-builder f13fc0ce17c3eaccb1d7cdb67aa124f60dfb610c, successful run 45315093859 |
| Visual source candidate | SagerNet/sing-box-for-apple c9cea9bf1187ea9031dc380be344c10328f57dc4 |

Run 98 cloned the mutable dev branch and logged Runestone baeb3cbf8332d26b4f7b4c175a01f288ebbf3e7f. The candidate is the dev history's last commit before the clone and has the matching submodule. The parent revision is not independently attested by that log. Build 99 is excluded.

The iPhone path is ClashClientApp → AppShellView → GoldenFlowHomeAdapter. ClashX replaces the visible home inside that adapter and retains its VPN actions, lifecycle events, error handling and sheet routing. The compact shell exposes dashboard, logs, tools and settings. Strategy groups use the iOS ClashProxiesSystemList with a two-column member grid, the existing member selection and measured latency stream. Management editors, connections, logs and settings reuse ProjectClash views; their detailed appearance is not yet visually certified against #98. All three full YAML pickers (new, quick add, edit) copy files before the original import handlers validate their content. OS file-open handoffs continue through the original import router. QR, subscription, auxiliary resource and backup workflows retain their original handlers.

The distribution includes the iOS app, Clash.framework and the packet tunnel. Controls/Widget and Share extensions are omitted from the iPhone product. Shared widget mailbox code is retained. Optional iCloud backup still uses the upstream entitlements. Source retains ProjectClash copyright and license notices and its bundled third-party notices. TrafficLineChart.swift comes from SagerNet/sing-box-for-apple, Copyright (C) 2022 nekohasekai, GPL-3.0-or-later. The upstream client and these modifications are distributed under the GNU GPL v3; see LICENSE. Original dependencies, their notices, and pinned source are obtained by the build scripts.

## Signing and device acceptance

The app requests com.huangenxu.clashx, its tunnel com.huangenxu.clashx.extension, and both share group.com.huangenxu.clashx. Sign the embedded framework, extension and app consistently. Use provisioning profiles authorizing packet-tunnel-provider and the shared group for both binaries. The checked-in build keeps optional iCloud capabilities; provision corresponding capabilities to test cloud backup. If a signer rewrites identifiers, update the generated Swift identifiers and project settings together. A document picker cannot supply Network Extension entitlements.

On iPhone 16 / iOS 27.0.1 verify:

- Install beside the existing sing-box. Check initial launch, light/dark appearance, compact tabs, native back gestures, group expansion and selected node against #98.
- Import .yaml and .yml from Files through new, quick add and edit. Cancel, import empty/invalid files, test an unavailable iCloud file, and verify the active valid profile survives. Relaunch and verify imported files no longer need the original.
- Test subscription and QR import/update, profile switching, VPN authorization/disable/enable and termination/relaunch, Wi-Fi/cellular handoff and long background use.
- With known-good credentials check SS, SS + v2ray-plugin WS/WSS (including the server's actual path, host, TLS and mux), VLESS Reality, Hysteria2 and Trojan. Verify expected TCP/UDP behavior, split DNS, DIRECT/REJECT, rule matches, selector, URL-Test and failover on a failed endpoint.
- Compare rate and totals against a sustained transfer; verify tunnel memory and live log/connection updates, close a connection, and check node latency and switching. Measure startup, large-profile loading, peak memory and recovery on the target device. Never commit endpoints or diagnostic captures with credentials.
