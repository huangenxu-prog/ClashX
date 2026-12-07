"""ClashX: pinned upstream presentation overlay. Never replace the native VPN or configuration action adapters."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
app = root / "apple/ClashClient/Sources"
ui = root / "apple/ClashClientUI/Sources/ClashClientUI/Features/Proxies"
shell = app / "ClashClientApp.swift"

def edit(path, old, new):
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"Missing or ambiguous anchor in {path}: {old[:100]}")
    path.write_text(source.replace(old, new))

# Approved emerald mint presentation tokens. No changes to actions, stores,
# models, configuration semantics, VPN extension, core or layout metrics.
design = root / "apple/ClashClientUI/Sources/ClashClientUI/Design"
accents = design / "ClashAccentRole.swift"
p = accents.read_text()
assert p.count("import SwiftUI\n") == 1
p = p.replace("import SwiftUI\n", "import SwiftUI\n#if os(iOS)\nimport UIKit\n#endif\n")
for role, token in {
    "blue": "selectedInk", "cyan": "upload", "green": "success",
    "indigo": "selectedInk", "orange": "start", "pink": "download",
    "purple": "selectedInk", "teal": "start"
}.items():
    anchor = f"case .{role}: .{role}"
    assert p.count(anchor) == 1
    p = p.replace(anchor, f"case .{role}: ClashXMintPalette.{token}")
p += """

// Centralized exact sRGB color tokens from the approved design.
public enum ClashXMintPalette {
    public static func rgb(_ hex: UInt32) -> Color {
        Color(.sRGB, red: Double((hex >> 16) & 255) / 255,
              green: Double((hex >> 8) & 255) / 255,
              blue: Double(hex & 255) / 255, opacity: 1)
    }

    private static func adaptive(_ light: UInt32, _ dark: UInt32) -> Color {
#if os(iOS)
        Color(uiColor: UIColor { traits in
            let hex = traits.userInterfaceStyle == .dark ? dark : light
            return UIColor(red: CGFloat((hex >> 16) & 255) / 255,
                           green: CGFloat((hex >> 8) & 255) / 255,
                           blue: CGFloat(hex & 255) / 255, alpha: 1)
        })
#else
        rgb(light)
#endif
    }

    public static var canvas: Color { adaptive(0xEEF3F2, 0x101917) }
    public static var surface: Color { adaptive(0xFFFFFF, 0x192623) }
    public static var start: Color { rgb(0x0F9D8A) }
    public static var end: Color { rgb(0x65D6B5) }
    public static var selectedFill: Color { adaptive(0xDDF3EC, 0x203D35) }
    public static var selectedInk: Color { adaptive(0x0C7C6D, 0x65D6B5) }
    public static var ink: Color { adaptive(0x162022, 0xE6F1ED) }
    public static var secondary: Color { adaptive(0x6E7D80, 0xA5B7B3) }
    public static var download: Color { rgb(0x12A38F) }
    public static var upload: Color { rgb(0x38C6B2) }
    public static var success: Color { rgb(0x16A34A) }
    public static var border: Color { adaptive(0xE1E8E7, 0x2C403A) }
    public static var shadow: Color { adaptive(0x627D79, 0x000000).opacity(0.12) }
    public static var gradient: LinearGradient {
        LinearGradient(colors: [start, end], startPoint: .leading, endPoint: .trailing)
    }
}
"""
accents.write_text(p)

# Shared upstream app palette: applies to configuration, rules, proxies
# and other native card-based surfaces without replacing their handlers.
theme = app / "ClashTheme.swift"
edit(theme, "private static let groupedCanvas = Color(uiColor: .systemGroupedBackground)",
     "private static let groupedCanvas = ClashXMintPalette.canvas")
edit(theme, "traits.userInterfaceStyle == .dark ? .black : .systemGroupedBackground",
     "traits.userInterfaceStyle == .dark ? .black : UIColor(ClashXMintPalette.canvas)")
edit(theme, "static let surface = Color(uiColor: .secondarySystemGroupedBackground)",
     "static let surface = ClashXMintPalette.surface")
edit(theme, "static let raisedFill = Color(uiColor: .tertiarySystemFill)",
     "static let raisedFill = ClashXMintPalette.selectedFill")
edit(theme, "static let separator = Color(uiColor: .separator)",
     "static let separator = ClashXMintPalette.border")

edit(app / "AppArchitecture/AppNavigation.swift", "    case home\n", "    case home\n    case proxies\n")
edit(app / "AppArchitecture/AppNavigation.swift", "case .proxies: .proxiesSheet", "case .proxies: nil")
edit(shell, "case .home, .proxies, .rules, .profiles: .home", "case .home, .rules, .profiles: .home\n        case .proxies: .proxies")
edit(shell, "case .activity, .utilities: .utilities", "case .activity, .utilities: .more")
edit(shell, "case .home: .home\n", "case .home: .home\n        case .proxies: .proxies\n")
edit(shell, """        if destination == .proxies, shellLayout == .compactTabs {
            pendingSessionPage = .proxies
        }""", """        if destination == .proxies, shellLayout == .compactTabs {
            pendingSessionPage = nil
            compactSessionPage = nil
        }""")

# Native configuration, rule, provider and activity screens are retained.
# Navigation only: no new profile creation or VPN pathways.
p = shell.read_text()
start = p.index("        TabView(selection: appTabSelection)")
end = p.index('        .accessibilityIdentifier("app.compact-tabs")', start)
edit(shell, p[start:end], """        TabView(selection: appTabSelection) {
            homeRoot
                .tabItem { Label("首页", systemImage: "house.fill") }
                .tag(AppTab.home)

            ClashFeatureNavigationContainer {
                regularRoot(for: .proxies)
            }
            .tabItem { Label("代理", systemImage: "point.3.connected.trianglepath.dotted") }
            .tag(AppTab.proxies)

            Group {
                if navigationState.selectedRoot == .utilities || navigationState.selectedRoot == .activity {
                    utilitiesRoot(ownsNavigationContainer: true)
                } else {
                    ClashFeatureNavigationContainer {
                        ScrollView {
                            VStack(alignment: .leading, spacing: 12) {
                                Text("配置").font(.largeTitle.bold()).padding(.bottom, 4)
                                Text("YAML 与规则管理").font(.subheadline).foregroundStyle(ClashXMintPalette.secondary)
                                VStack(spacing: 0) {
                                    if let current = profiles.profiles.first(where: { $0.id == profiles.activeProfileID }) {
                                        HStack {
                                            VStack(alignment: .leading, spacing: 5) {
                                                Text("当前配置").font(.caption).foregroundStyle(ClashXMintPalette.secondary)
                                                Text(ProfileRowPresentation.label(for: current, locale: .current))
                                                    .font(.title3.bold()).lineLimit(2)
                                            }
                                            Spacer()
                                            Image(systemName: "doc.text").foregroundStyle(ClashXMintPalette.start)
                                        }
                                        .padding(14)
                                        Divider().padding(.leading, 14)
                                        if profiles.hasEditableSource(for: current) {
                                            NavigationLink {
                                                ProfileSourceEditorLoader(profile: current, model: profiles)
                                                    .configurationEditorOwnsItsScreen()
                                            } label: {
                                                clashXRow("编辑 YAML / 保存校验", icon: "pencil")
                                            }
                                            Divider().padding(.leading, 48)
                                        }
                                    }
                                    Button { navigate(to: .profiles) } label: {
                                        clashXRow("本地配置 / 在线订阅 / 导出", icon: "doc.text")
                                    }
                                    Divider().padding(.leading, 48)
                                    NavigationLink { regularRoot(for: .rules) } label: {
                                        clashXRow("分流规则", icon: "line.3.horizontal.decrease")
                                    }
                                    Divider().padding(.leading, 48)
                                    NavigationLink { regularDestination(for: .utilities(.providers)) } label: {
                                        clashXRow("规则集 / 提供者", icon: "shippingbox")
                                    }
                                }
                                .background(ClashXMintPalette.surface, in: RoundedRectangle(cornerRadius: 18))
                                VStack(spacing: 0) {
                                    NavigationLink {
                                        regularDestination(for: .utilities(.logs))
                                    } label: { clashXRow("基础日志", icon: "list.bullet.rectangle") }
                                    Divider().padding(.leading, 48)
                                    NavigationLink {
                                        regularDestination(for: .utilities(.requests))
                                    } label: { clashXRow("请求与连接", icon: "list.bullet") }
                                    Divider().padding(.leading, 48)
                                    NavigationLink {
                                        GoldenFlowMoreDestinationAdapter(
                                            vpn: vpn, command: command, preferences: preferences,
                                            destination: .tunnel, usesRegularDetailLayout: false)
                                    } label: { clashXRow("VPN 与路由设置", icon: "network") }
                                }
                                .background(ClashXMintPalette.surface, in: RoundedRectangle(cornerRadius: 18))
                            }
                            .buttonStyle(.plain)
                            .padding(16)
                            .foregroundStyle(ClashXMintPalette.ink)
                        }
                        .background(ClashXMintPalette.canvas.ignoresSafeArea())
                    }
                }
            }
            .tabItem { Label("配置", systemImage: "square.stack") }
            .tag(AppTab.more)
        }
        .tint(ClashXMintPalette.selectedInk)
""")
p = shell.read_text()
p += """

private func clashXRow(_ title: String, icon: String) -> some View {
    HStack(spacing: 12) {
        Image(systemName: icon).foregroundStyle(ClashXMintPalette.selectedInk)
            .frame(width: 24)
        Text(title).foregroundStyle(ClashXMintPalette.ink)
        Spacer()
        Image(systemName: "chevron.right").font(.caption.weight(.semibold))
            .foregroundStyle(ClashXMintPalette.secondary)
    }
    .padding(14)
    .contentShape(Rectangle())
}
"""
shell.write_text(p)

groups = ui / "ClashProxiesView.swift"
# Use the upstream card/accordion renderer, not list rows squeezed into cards.
# The card renderer already implements selection, testing, scripts, refusals,
# search, incremental rendering and scroll-to-selection.
p = groups.read_text()
start = p.index("    private var root: some View {")
end = p.index("    private var legacyRoot: some View {", start)
edit(groups, p[start:end], """    private var root: some View {
        legacyRoot
    }

""")

# Only the existing local backup and restore controls remain reachable.
backup_ui = app / "ConfigUI/BackupRestoreView.swift"
p = backup_ui.read_text()
start = p.index("            if dataScope == .ordinary {", p.index("private var operatingBody"))
end = p.index("            Section {\n                Button {\n                    guard let workingDir, !exporting", start)
edit(backup_ui, p[start:end], "")
p = backup_ui.read_text()
start = p.index('        .alert(\n            "Sync Profiles to Apple TV?"')
end = p.index("        .fileExporter(", start)
edit(backup_ui, p[start:end], "")
edit(backup_ui, "        .task { resolveICloud() }\n", "")

# Remove automatic iCloud startup/lifecycle hooks; local backup remains.
edit(shell, "            ICloudAutoBackup.shared.start()\n", "")
edit(shell, "            ICloudAutoBackup.shared.setForeground(phase == .active)\n", "")


# Fixed visual identity, with system/light/dark selection retained.
appearance = app / "ConfigUI/AppSettingsViews.swift"
p = appearance.read_text()
start = p.index("            Section {", p.index("struct AppearanceSettingsView"))
end = p.index('            Section {\n                Picker(\n                    "Theme Mode"', start)
edit(appearance, p[start:end], "")
p = appearance.read_text()
start = p.index('                Picker(\n                    "Accent Color"', p.index("struct AppearanceSettingsView"))
end = p.index('            } header: {\n                Text("Theme")', start)
edit(appearance, p[start:end], "")
edit(shell, ".tint(preferences.accent.color)", ".tint(Color(red: 0.62, green: 0.34, blue: 1))")
# Keep the full module and JavaScript lifecycle, including scheduled scripts.


# Shared tint. Keep the original profile editor, importer/online update,
# action capability checks and native presentation recovery.
p = shell.read_text()
p = p.replace(".tint(Color(red: 0.62, green: 0.34, blue: 1))", ".tint(ClashXMintPalette.selectedInk)")
shell.write_text(p)

# Reference design is rendered inside the real upstream Home view.
# The adapter, sharedActions, snapshot and observable traffic feed remain intact.
home = root / "apple/ClashClientUI/Sources/ClashClientUI/Features/Home/ClashHomeView.swift"
p = home.read_text()
anchor = '    public var body: some View {\n        let _ = ClashPerf.count("home.body")'
assert p.count(anchor) == 1
p = p.replace(anchor, """    public var body: some View {
        if presentationClass == .compactTouch {
            mintDashboard
        } else {
            originalBody
        }
    }

    @ViewBuilder
    private var originalBody: some View {
        let _ = ClashPerf.count("home.body")""")
i = p.index("    @ViewBuilder\n    private var rootCanvas: some View {")
p = p[:i] + r'''
    @GestureState private var mintSlide: CGFloat = 0

    private var mintDashboard: some View {
        GeometryReader { geometry in
            ScrollView {
                VStack(alignment: .leading, spacing: 10) {
                    HStack(spacing: 10) {
                        Image(systemName: "cat.fill")
                            .font(.system(size: 24, weight: .semibold))
                            .foregroundStyle(.white)
                            .frame(width: 44, height: 44)
                            .background(ClashXMintPalette.gradient, in: RoundedRectangle(cornerRadius: 12))
                        Text("ClashX").font(.system(size: 32, weight: .bold))
                        Spacer()
                    }
                    .padding(.vertical, 7)
                    mintStartCard
                    mintModeCard
                    commonCard(.traffic)
                    mintNetworkCard(extra: max(0, min(60, geometry.size.height - 650)))
                }
                .frame(minHeight: max(0, geometry.size.height - 24), alignment: .top)
                .padding(.horizontal, 14)
                .padding(.vertical, 10)
                .foregroundStyle(ClashXMintPalette.ink)
            }
            .background(ClashXMintPalette.canvas.ignoresSafeArea())
        }
        .accessibilityIdentifier("home.root")
    }

    private var mintStartCard: some View {
        mintPanel {
            GeometryReader { g in
                let travel = max(0, g.size.width - 52)
                let enabled = connection.primaryActionEnabled && !snapshot.home.isProfileActionInFlight
                ZStack(alignment: .leading) {
                    Capsule().fill(ClashXMintPalette.gradient)
                    if let title = connection.primaryActionTitle {
                        Text(ClashCopy.key(connection.primaryAction == .connect ? "启动代理" : title))
                            .font(.headline.bold()).foregroundStyle(.white)
                            .frame(maxWidth: .infinity)
                    } else {
                        ProgressView().tint(.white).frame(maxWidth: .infinity)
                    }
                    Image(systemName: "power")
                        .font(.title2.weight(.semibold))
                        .foregroundStyle(ClashXMintPalette.selectedInk)
                        .frame(width: 44, height: 44)
                        .background(ClashXMintPalette.surface, in: Circle())
                        .offset(x: 4 + min(max(mintSlide, 0), travel))
                }
                .contentShape(Capsule())
                .gesture(DragGesture(minimumDistance: 10)
                    .updating($mintSlide) { value, state, _ in
                        if enabled { state = value.translation.width }
                    }
                    .onEnded { value in
                        if enabled && value.translation.width >= max(24, travel * 0.6) {
                            send(.performPrimaryAction(connection.primaryAction))
                        }
                    })
                .onTapGesture {
                    if enabled { send(.performPrimaryAction(connection.primaryAction)) }
                }
                .opacity(enabled ? 1 : 0.55)
                .accessibilityElement(children: .ignore)
                .accessibilityLabel(Text(ClashCopy.key(connection.primaryActionTitle ?? connection.title)))
                .accessibilityAddTraits(.isButton)
                .accessibilityAction {
                    if enabled { send(.performPrimaryAction(connection.primaryAction)) }
                }
                .accessibilityIdentifier("overview.connection.action")
            }
            .frame(height: 52)
            HStack(spacing: 8) {
                VStack(spacing: 5) {
                    HStack(spacing: 4) {
                        Circle().fill(connection.phase == .connected ? ClashXMintPalette.success : ClashXMintPalette.secondary)
                            .frame(width: 8, height: 8)
                        Text(ClashCopy.key(connection.title)).font(.subheadline.bold()).lineLimit(1).minimumScaleFactor(0.65)
                    }
                    Text("当前状态").font(.caption).foregroundStyle(ClashXMintPalette.secondary)
                }
                .frame(maxWidth: .infinity)
                Divider().frame(height: 34)
                VStack(spacing: 5) {
                    TimelineView(.periodic(from: .now, by: 1)) { context in
                        let seconds = connection.phase == .connected
                            ? ClashConnectionDuration.secondsElapsed(sinceUnixSeconds: snapshot.home.traffic.coreStartedAtUnixSeconds, now: context.date)
                            : nil
                        Text(seconds.map { ClashConnectionDuration.text(secondsElapsed: $0, locale: locale) } ?? "00:00:00")
                            .font(.subheadline.bold().monospacedDigit()).lineLimit(1).minimumScaleFactor(0.65)
                    }
                    Text("连接时长").font(.caption).foregroundStyle(ClashXMintPalette.secondary)
                }
                .frame(maxWidth: .infinity)
                Divider().frame(height: 34)
                Button { send(.openProfiles) } label: {
                    VStack(spacing: 5) {
                        Text(clash: profileChip.title).font(.subheadline.bold()).lineLimit(1).minimumScaleFactor(0.65)
                        Text("当前配置").font(.caption).foregroundStyle(ClashXMintPalette.secondary)
                    }
                    .frame(maxWidth: .infinity)
                }
                .buttonStyle(.plain)
            }
            .padding(.top, 7)
            connectionReason
        }
    }

    private var mintModeCard: some View {
        HStack(spacing: 4) {
            ForEach([AppleClientOutboundMode.rule, .global, .direct], id: \.rawValue) { mode in
                let selected = snapshot.home.routing.mode == mode
                Button {
                    Task { try? await actions.perform(.setOutboundMode(mode), allowedBy: snapshot) }
                } label: {
                    Label(mode == .rule ? "规则" : mode == .global ? "全局" : "直连",
                          systemImage: mode == .rule ? "cube" : mode == .global ? "globe" : "arrow.left.arrow.right")
                        .font(.subheadline.weight(.semibold))
                        .frame(maxWidth: .infinity, minHeight: 36)
                        .foregroundStyle(selected ? ClashXMintPalette.selectedInk : ClashXMintPalette.ink)
                        .background(selected ? ClashXMintPalette.selectedFill : Color.clear, in: Capsule())
                }
                .buttonStyle(.plain)
                .disabled(snapshot.selectedProfile == nil)
            }
        }
        .padding(5)
        .background(ClashXMintPalette.surface, in: RoundedRectangle(cornerRadius: 22))
    }

    private func mintNetworkCard(extra: CGFloat) -> some View {
        mintPanel {
            mintDetail("网络地址", symbol: "wifi", value: snapshot.home.lanAddress ?? "—")
            Divider().overlay(ClashXMintPalette.border)
            mintDetail("出口节点", symbol: "server.rack", value: snapshot.connection.selectedRouteName ?? (connection.phase != .connected ? "—" : snapshot.home.routing.mode == .rule ? "按规则分流" : snapshot.home.routing.mode == .direct ? "DIRECT" : "—"))
                .padding(.vertical, extra / 8)
            Divider().overlay(ClashXMintPalette.border)
            mintDetail("延迟", symbol: "clock", value: snapshot.connection.selectedRouteDelayMilliseconds.map { "\($0) ms" } ?? "—",
                       tint: snapshot.connection.selectedRouteDelayMilliseconds == nil ? ClashXMintPalette.secondary : ClashXMintPalette.success)
                .padding(.vertical, extra / 8)
            Divider().overlay(ClashXMintPalette.border)
            mintDetail("出口 IP", symbol: "location", value: snapshot.home.egress.address ?? "—")
                .padding(.vertical, extra / 8)
        }
    }

    private func mintDetail(_ title: String, symbol: String, value: String, tint: Color = ClashXMintPalette.ink) -> some View {
        HStack(spacing: 9) {
            Image(systemName: symbol).foregroundStyle(ClashXMintPalette.start).frame(width: 22)
            Text(title).foregroundStyle(ClashXMintPalette.secondary)
            Spacer()
            Text(value).fontWeight(.semibold).foregroundStyle(tint).lineLimit(1).minimumScaleFactor(0.7)
        }
        .font(.subheadline)
        .frame(minHeight: 26)
    }

    private func mintPanel<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 8, content: content)
            .padding(13)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(ClashXMintPalette.surface, in: RoundedRectangle(cornerRadius: 20))
            .overlay { RoundedRectangle(cornerRadius: 20).strokeBorder(ClashXMintPalette.border, lineWidth: 0.8) }
            .shadow(color: ClashXMintPalette.shadow, radius: 5, x: 0, y: 3)
    }

''' + p[i:]
# Keep the real traffic feed, formatters and totals; only change the card body.
i = p.index("private struct ClashHomeTrafficCard<")
a = p.index("        ClashHomePrimaryPageCard(palette: palette) {", i)
b = p.index("        .accessibilityElement(children: .contain)", a)
p = p[:a] + r'''        VStack(spacing: 10) {
            HStack(spacing: 10) {
                mintMetric("下载速度", symbol: .arrowDown, color: ClashXMintPalette.download,
                           rate: traffic.downloadBytesPerSecond, history: traffic.downloadRatesBytesPerSecond)
                mintMetric("上传速度", symbol: .arrowUp, color: ClashXMintPalette.upload,
                           rate: traffic.uploadBytesPerSecond, history: traffic.uploadRatesBytesPerSecond)
            }
            mintTrafficPanel {
                HStack {
                    Label("累计流量", systemImage: "cylinder").font(.subheadline.bold())
                    Spacer()
                    Text("本次连接").font(.caption).foregroundStyle(ClashXMintPalette.secondary)
                }
                let total = traffic.downloadTotalBytes.addingReportingOverflow(traffic.uploadTotalBytes)
                let bytes = total.overflow ? Int64.max : total.partialValue
                HStack {
                    Text(ClashHomeByteCountFormatter.string(bytes)).font(.title2.bold().monospacedDigit())
                    Spacer()
                    Text("↓ " + ClashHomeByteCountFormatter.string(traffic.downloadTotalBytes))
                    Text("↑ " + ClashHomeByteCountFormatter.string(traffic.uploadTotalBytes))
                }
                .font(.caption.weight(.medium))
                .lineLimit(1).minimumScaleFactor(0.65)
                GeometryReader { g in
                    let ratio = bytes > 0 ? min(1, Double(traffic.downloadTotalBytes) / Double(bytes)) : 0
                    ZStack(alignment: .leading) {
                        Capsule().fill(ClashXMintPalette.border)
                        Capsule().fill(ClashXMintPalette.gradient).frame(width: g.size.width * CGFloat(ratio))
                    }
                }
                .frame(height: 7)
                .accessibilityLabel("下载流量占比")
            }
        }
''' + p[b:]
i = p.index("    private var standardBody:", i)
p = p[:i] + r'''
    private func mintMetric(_ title: String, symbol: ClashSymbol, color: Color, rate: Int64, history: [Int64]) -> some View {
        mintTrafficPanel {
            HStack(spacing: 6) {
                icon(symbol).foregroundStyle(color)
                Text(title).font(.caption).foregroundStyle(ClashXMintPalette.secondary)
            }
            Text(ClashHomeByteRateFormatter.string(rate, unit: throughputUnit))
                .font(.title2.bold().monospacedDigit()).lineLimit(1).minimumScaleFactor(0.6)
            ClashRateSparkline(series: [.init(values: history.count > 1 ? ClashTrafficSeries.normalized(history) : [0, 0], tint: color)])
                .frame(height: 38)
        }
    }

    private func mintTrafficPanel<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 8, content: content)
            .padding(13)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(ClashXMintPalette.surface, in: RoundedRectangle(cornerRadius: 20))
            .overlay { RoundedRectangle(cornerRadius: 20).strokeBorder(ClashXMintPalette.border, lineWidth: 0.8) }
            .shadow(color: ClashXMintPalette.shadow, radius: 5, x: 0, y: 3)
    }

''' + p[i:]
home.write_text(p)
p = groups.read_text()
for before, after in [
    ("tab == active ? Color.blue : Color.primary", "tab == active ? ClashXMintPalette.selectedInk : ClashXMintPalette.ink"),
    ("Color.blue.opacity(0.12)", "ClashXMintPalette.selectedFill"),
    ("Color.blue.opacity(0.45)", "ClashXMintPalette.start.opacity(0.45)"),
]:
    assert p.count(before) == 1, before
    p = p.replace(before, after)
groups.write_text(p)
assert "ClashClientUI.ClashHomeView(" in (app / "ConfigUI/GoldenFlowHomeView.swift").read_text()
assert "importEditableYAML" not in (app / "ConfigUI/ProfileQuickAddCard.swift").read_text()
print("NATIVE_HOME_OK: upstream action adapter, configuration workflow and traffic feed restored")


# Remove the independently-audited client diagnostic features completely.
# Keep core Go SDK APIs, the shared network path observer, node latency and
# network policy unchanged: those also serve retained proxy functionality.
utils = app / "ConfigUI/GoldenFlowUtilitiesView.swift"
p = utils.read_text()
for anchor, count in [
    ("    @ObservedObject var networkQuality: NetworkQualityModel\n", 2),
    ("    @ObservedObject var stun: STUNTestModel\n", 2),
    ("                    networkQuality: networkQuality,\n", 1),
    ("                    stun: stun,\n", 1),
    ("                networkQualitySummary: networkQuality.summary,\n", 1),
    ("                stunSummary: stun.summary,\n", 1),
    ("        self.networkQuality = networkQuality\n", 1),
    ("        self.stun = stun\n", 1),
]:
    assert p.count(anchor) == count, anchor
    p = p.replace(anchor, "")
anchor = "networkQuality: NetworkQualityModel, stun: STUNTestModel, proxyShare: ProxyShareModel,"
assert p.count(anchor) == 1
p = p.replace(anchor, "proxyShare: ProxyShareModel,")
anchor = "&& lhs.networkQuality === rhs.networkQuality && lhs.stun === rhs.stun && lhs.proxyShare === rhs.proxyShare"
assert p.count(anchor) == 1
p = p.replace(anchor, "&& lhs.proxyShare === rhs.proxyShare")
anchor = "            case .networkQuality:\n                NetworkQualityView(model: networkQuality)\n            case .stun:\n                STUNTestView(model: stun)"
assert p.count(anchor) == 1
# Compatibility-only enum values may exist in legacy persisted navigation
# state. They no longer instantiate any diagnostic implementation.
p = p.replace(anchor, "            case .networkQuality, .stun:\n                EmptyView()")
utils.write_text(p)
p = shell.read_text()
for anchor in [
    "    @StateObject private var networkQuality = NetworkQualityModel()\n",
    "    @StateObject private var stun = STUNTestModel()\n",
    "            stun.bind(command: command)\n",
]:
    assert p.count(anchor) == 1, anchor
    p = p.replace(anchor, "")
import re
for label in ("networkQuality: networkQuality,", "stun: stun,"):
    p, count = re.subn(r"(?m)^[ \t]+" + re.escape(label) + r"\n", "", p)
    assert count == 2, label
shell.write_text(p)
catalog = root / "apple/ClashClientUI/Sources/ClashClientUI/Features/Utilities/ClashUtilitiesCatalog.swift"
edit(catalog, "destinations: [.networkQuality, .stun, .dnsQuery, .proxyShare]",
     "destinations: [.dnsQuery]")
edit(catalog, "destinations: [.runtime, .providers, .diagnosticsInbox]",
     "destinations: [.providers]")
for name in ("NetworkQualityModel.swift", "NetworkQualityView.swift", "STUNTestModel.swift", "STUNTestView.swift"):
    path = app / name
    path.unlink()
    print("REMOVED_CLIENT_FEATURE", path.relative_to(root))

# Read the existing app-wide NetworkPathObserver for the dashboard. No new
# polling, tunnel settings or service calls are introduced.
adapter = app / "ConfigUI/GoldenFlowHomeView.swift"
p = adapter.read_text()
anchor = '    @ObservedObject var vpn: VPNController'
# The pinned file may contain several helper views; insert into the adapter
# declaration itself, rather than matching an unrelated helper.
idx = p.index("struct GoldenFlowHomeAdapter:")
pos = p.index("\n", idx) + 1
p = p[:pos] + "    @ObservedObject private var mintNetworkPath = NetworkPathObserver.shared\n" + p[pos:]
anchor = '        .environment(\\.clashTrafficFeed, trafficFeedOwner.feed)'
assert p.count(anchor) == 1
p = p.replace(anchor, anchor + "\n        .environment(\\.clashXNetworkType, mintNetworkPath.snapshot.interface.title)")
adapter.write_text(p)
p = home.read_text()
anchor = "    @GestureState private var mintSlide: CGFloat = 0"
assert p.count(anchor) == 1
p = p.replace(anchor, "    @Environment(\\.clashXNetworkType) private var mintNetworkType\n" + anchor)
p = p.replace('mintDetail("网络地址", symbol: "wifi", value: snapshot.home.lanAddress ?? "—")',
              'mintDetail("网络类型", symbol: "wifi", value: mintNetworkType)\n                .padding(.vertical, extra / 8)')
p += r'''

private struct ClashXNetworkTypeKey: EnvironmentKey {
    static let defaultValue = "—"
}
public extension EnvironmentValues {
    var clashXNetworkType: String {
        get { self[ClashXNetworkTypeKey.self] }
        set { self[ClashXNetworkTypeKey.self] = newValue }
    }
}
'''
home.write_text(p)
print("PRUNE_OK: standalone network quality and STUN client implementations removed")


# #23 device crash: AppShellView.body.getter exhausted the main-thread stack
# while decoding nested generic types. Introduce fixed, shallow type-erasure
# boundaries, preserving modifier order, identity, actions and state ownership.
p = shell.read_text()
start = p.index("    var body: some View {", p.index("struct AppShellView"))
end = p.index("\n    }\n", start)
body = p[start:end]
assert body.count("        debugGateShell\n") == 1
body = body.replace("        debugGateShell\n", "        let stage0 = AnyView(debugGateShell\n", 1)
boundaries = [
    "        .task { await loseTheProfileSheetIfRequested() }",
    "        .clashSheet(item: shellSheet, onDismiss: activeRuntimeDidChange)",
    "        .transformEnvironment(\\.locale)",
    "        .task {\n",
    "        .onReceive(profiles.$activeProfileID",
    "        .onChange(of: command.tunnelIsUp)",
    "        .onReceive(\n            NotificationCenter.default.publisher(",
    "        .modifier(InstallLinkConfirmationAlert(",
    "        .onChange(of: scenePhase) { phase in",
    "        .task {\n",
    "        .onReceive(NotificationCenter.default.publisher(for: ProviderFirstLoadRetry.didRefreshNotification))",
    "        .onOpenURL { url in",
    "        .onReceive(NotificationCenter.default.publisher(for: .clashModeChosenElsewhere)",
]
cursor = 0
for stage, marker in enumerate(boundaries, 1):
    pos = body.index(marker, cursor)
    insertion = f"        )\n        let stage{stage} = AnyView(stage{stage - 1}\n"
    body = body[:pos] + insertion + body[pos:]
    cursor = pos + len(insertion) + len(marker)
body += f"\n        )\n        return stage{len(boundaries)}"
p = p[:start] + body + p[end:]
# Break the compact/regular shell and heavyweight navigation destination type
# propagation before it reaches the top-level SwiftUI body.
for before, after in [
    ("case .compactTabs:\n                compactTabShell", "case .compactTabs:\n                AnyView(compactTabShell)"),
    ("case .regularSidebar:\n                regularSidebarShell", "case .regularSidebar:\n                AnyView(regularSidebarShell)"),
    ('            homeRoot\n                .tabItem { Label("首页"', '            AnyView(homeRoot)\n                .tabItem { Label("首页"'),
    ("                regularRoot(for: .proxies)\n            }\n            .tabItem", "                AnyView(regularRoot(for: .proxies))\n            }\n            .tabItem"),
    ("                    utilitiesRoot(ownsNavigationContainer: true)\n                } else", "                    AnyView(utilitiesRoot(ownsNavigationContainer: true))\n                } else"),
    ("NavigationLink { regularRoot(for: .rules) }", "NavigationLink { AnyView(regularRoot(for: .rules)) }"),
    ("NavigationLink { regularDestination(for: .utilities(.providers)) }", "NavigationLink { AnyView(regularDestination(for: .utilities(.providers))) }"),
    ("                                        regularDestination(for: .utilities(.logs))", "                                        AnyView(regularDestination(for: .utilities(.logs)))"),
    ("                                        regularDestination(for: .utilities(.requests))", "                                        AnyView(regularDestination(for: .utilities(.requests)))"),
]:
    assert p.count(before) == 1, before
    p = p.replace(before, after)
shell.write_text(p)

# Preserve existing Home layout and all native action handlers; only stop
# opaque generic types from combining the upstream and custom hierarchies.
p = home.read_text()
anchor = """        if presentationClass == .compactTouch {
            mintDashboard
        } else {
            originalBody
        }"""
assert p.count(anchor) == 1
p = p.replace(anchor, """        if presentationClass == .compactTouch {
            AnyView(mintDashboard)
        } else {
            AnyView(originalBody)
        }""")
home.write_text(p)
assert "return stage13" in shell.read_text()
print("STACK_DEPTH_OK: bounded AppShellView modifier stages and navigation type boundaries")
