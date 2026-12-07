"""Adapt the pinned, live iOS surfaces. Refuse ambiguous upstream changes."""
from pathlib import Path
from shutil import copyfile
import sys

root = Path(sys.argv[1])
app = root / "apple/ClashClient/Sources"
ui = root / "apple/ClashClientUI/Sources/ClashClientUI/Features/Proxies"
copyfile(Path(__file__).resolve().parents[1] / "overlay/ClashXDashboard.swift",
         app / "ConfigUI/ClashXDashboard.swift")

copyfile(Path(__file__).resolve().parents[1] / "overlay/TrafficLineChart.swift",
         app / "ConfigUI/TrafficLineChart.swift")

def edit(path, old, new):
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"Missing or ambiguous anchor in {path}: {old[:80]}")
    path.write_text(source.replace(old, new))

home = app / "ConfigUI/GoldenFlowHomeView.swift"
source = home.read_text()
start = source.index("        ClashClientUI.ClashHomeView(")
end = source.index("        .environment(", start)
edit(home, source[start:end], """        ClashXDashboard(
            connection: homeSnapshot.home.connection,
            profileName: currentProfile.map { ProfileRowPresentation.label(for: $0, locale: .current) },
            command: command, perform: perform, openConnections: openConnections
        )
""")
for old, new in [
    ("    let openLogs: () -> Void", "    let openConnections: () -> Void"),
    ("        openLogs: @escaping () -> Void,", "        openConnections: @escaping () -> Void,"),
    ("        self.openLogs = openLogs", "        self.openConnections = openConnections"),
]:
    edit(home, old, new + "\n" + old)

shell = app / "ClashClientApp.swift"
edit(shell, "            openLogs: {", """            openConnections: {
                activityLens = .connections
                navigate(to: .utilities(.connections))
            },
            openLogs: {""")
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
            .tabItem { Label("代理", systemImage: "square.grid.2x2.fill") }
            .tag(AppTab.proxies)

            Group {
                if navigationState.selectedRoot == .utilities || navigationState.selectedRoot == .activity {
                    utilitiesRoot(ownsNavigationContainer: true)
                } else {
                    ClashFeatureNavigationContainer {
                        ScrollView {
                            VStack(alignment: .leading, spacing: 14) {
                                Text("配置").font(.footnote.weight(.semibold)).foregroundStyle(.secondary)
                                VStack(spacing: 0) {
                                    Button { navigate(to: .profiles) } label: {
                                    Label("配置管理 · 订阅与导入", systemImage: "folder")
                                    }
                                }
                                .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
                                Text("活动").font(.footnote.weight(.semibold)).foregroundStyle(.secondary)
                                VStack(spacing: 0) {
                                    Button {
                                        activityLens = .logs
                                        navigate(to: .utilities(.activity))
                                    } label: { clashXSettingsRow("日志", icon: "list.bullet.rectangle", color: .orange) }
                                    Divider().padding(.leading, 56)
                                    Button { navigate(to: .utilities(.root)) } label: {
                                    Label("网络工具", systemImage: "terminal")
                                    }
                                }
                                .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
                                Text("高级").font(.footnote.weight(.semibold)).foregroundStyle(.secondary)
                                VStack(spacing: 0) {
                                    NavigationLink {
                                        moreRoot(ownsNavigationContainer: false)
                                    } label: { clashXSettingsRow("高级设置与外观", icon: "gearshape.fill", color: .indigo) }
                                }
                                .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
                            }
                            .buttonStyle(.plain)
                            .padding(16)
                        }
                        .background(Color(uiColor: .systemGroupedBackground))
                        .navigationTitle("设置")
                    }
                }
            }
            .tabItem { Label("设置", systemImage: "gearshape.fill") }
            .tag(AppTab.more)
        }
        .tint(Color(red: 0.62, green: 0.34, blue: 1))
""")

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

# Compact client: keep essential utilities only; retain underlying enums and
# core integrations so existing deep links and profile semantics remain valid.
features = root / "apple/ClashClientUI/Sources/ClashClientUI/Features"
catalog = features / "Utilities/ClashUtilitiesCatalog.swift"
edit(catalog, "destinations: [.networkQuality, .stun, .dnsQuery, .proxyShare]", "destinations: []")
edit(catalog, "destinations: [.runtime, .providers, .diagnosticsInbox]", "destinations: [.providers]")
# Remove the now-empty section rather than showing an empty tools heading.
p = catalog.read_text()
start = p.index("        ClashUtilitiesSectionDescriptor(\n            id: .networkTools,")
end = p.index("        ClashUtilitiesSectionDescriptor(", start + 1)
edit(catalog, p[start:end], "")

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

# A native configuration sheet, independent of the upstream door/presenter
# recovery machinery. Both compact entry points open the same live importer.
edit(shell, "    @StateObject private var profileImports = ProfileImportRouter()", """    @StateObject private var profileImports = ProfileImportRouter()
    @State private var clashXConfigurationPresented = false""")
edit(shell, "            openProfiles: {", """            openProfiles: {
                if shellLayout == .compactTabs {
                    clashXConfigurationPresented = true
                    return
                }""")
edit(shell, 'Button { navigate(to: .profiles) } label: {\n                                    Label("配置管理 · 订阅与导入", systemImage: "folder")', 'Button { clashXConfigurationPresented = true } label: {\n                                    Label("导入配置 / 配置管理", systemImage: "folder.badge.plus")')
edit(shell, '        .accessibilityIdentifier("app.compact-tabs")', """        .sheet(isPresented: $clashXConfigurationPresented) {
            ClashXConfigurationPage(profiles: profiles, importRouter: profileImports,
                                    command: command, onChanged: activeRuntimeDidChange)
        }
        .accessibilityIdentifier("app.compact-tabs")""")
edit(home, '            throughDoor("home.profiles", openProfiles)', '            openProfiles()')
edit(home, '            throughDoor("home.primary-action", openProfiles)', '            openProfiles()')
dashboard = app / "ConfigUI/ClashXDashboard.swift"
edit(dashboard, 'Text(profileName ?? "选择配置")', 'Text(profileName ?? "导入配置（本地 YAML / 订阅）")')
p = shell.read_text()
p += """

// Explicit entry point for complete configuration import. The original
// ProfileQuickAddController performs the real YAML parsing/persistence.
private struct ClashXConfigurationPage: View {
    let profiles: ProfilesViewModel
    let importRouter: ProfileImportRouter
    let command: ClashCommandClient
    let onChanged: () -> Void
    @Environment(\\.dismiss) private var dismiss
    @StateObject private var importer: ProfileQuickAddController
    @State private var sawBusy = false
    @State private var imported = false

    init(profiles: ProfilesViewModel, importRouter: ProfileImportRouter,
         command: ClashCommandClient, onChanged: @escaping () -> Void) {
        self.profiles = profiles
        self.importRouter = importRouter
        self.command = command
        self.onChanged = onChanged
        _importer = StateObject(wrappedValue: ProfileQuickAddController(model: profiles, target: .profile))
    }

    var body: some View {
        NavigationView {
            Form {
                Section("本地配置") {
                    Button {
                        imported = false
                        importer.showsImporter = true
                    } label: {
                        Label("导入本地 YAML 文件", systemImage: "doc.badge.plus")
                    }
                    .disabled(importer.state.isBusy)
                    .accessibilityIdentifier("clashx.import.local")
                }
                Section("订阅地址") {
                    TextField("https://example.com/config.yaml", text: $importer.state.text)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    Button("添加订阅") {
                        imported = false
                        importer.submitTyped()
                    }
                    .disabled(!importer.state.canSubmit)
                }
                Section("配置管理") {
                    NavigationLink {
                        ShellProfileCenter(profiles: profiles, importRouter: importRouter,
                                           initialDestination: .profiles, ownsNavigationContainer: false,
                                           onActiveRuntimeChanged: onChanged, selections: command)
                    } label: {
                        Label("已保存的配置", systemImage: "folder")
                    }
                }
                if importer.state.isBusy {
                    Section { ProgressView("正在验证并导入配置…") }
                }
                if case .failed(let message) = importer.state.phase {
                    Section { Text(message).foregroundStyle(.red) }
                }
                if imported {
                    Section { Label("配置已导入", systemImage: "checkmark.circle.fill").foregroundStyle(.green) }
                }
            }
            .navigationTitle("导入配置")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("完成") { dismiss() }
                }
            }
            .clashXFileImporter(isPresented: $importer.showsImporter,
                                allowedContentTypes: importer.importContentTypes,
                                allowsMultipleSelection: false) { result in
                importer.importFile(result)
            }
            .onChange(of: importer.state.phase) { phase in
                if importer.state.isBusy { sawBusy = true }
                else if sawBusy {
                    sawBusy = false
                    if case .idle = phase {
                        imported = true
                        onChanged()
                    }
                }
            }
        }
        .navigationViewStyle(.stack)
    }
}
"""
shell.write_text(p)


# Report the actual storage state and preserve the underlying import failure
# reason. Never fake a shared container using private app storage.
edit(shell, '                Section("本地配置") {', '''                Section("存储权限") {
                    if ClashAppIdentifiers.appGroupContainer == nil {
                        Text("App Group 不可用：当前签名未提供可访问的共享容器。VPN 扩展也需要该权限。")
                            .foregroundStyle(.red)
                    } else {
                        Label("共享容器可用", systemImage: "checkmark.circle")
                            .foregroundStyle(.green)
                    }
                }
                Section("本地配置") {''')
quick = app / "ConfigUI/ProfileQuickAddCard.swift"
edit(quick, "                    classified?.localizedDescription ?? error.localizedDescription,",
     "                    (classified?.localizedDescription ?? error.localizedDescription) + \"\\n\" + error.localizedDescription,")


# Editable built-in YAML: never embed user server credentials in source or IPA.
# This route supplies bytes directly to the original profile creation pipeline,
# bypassing the file picker and clipboard classification.
edit(quick, "    func importFile(_ result: Result<[URL], Error>) {", '''    func importEditableYAML(_ text: String) {
        guard !state.isBusy else { return }
        let data = Data(text.utf8)
        guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            state.fail("配置内容不能为空")
            return
        }
        guard data.count <= ProfileShareInbox.defaultMaximumBytes else {
            state.fail("配置文件过大")
            return
        }
        state.accept(.document(fileName: "ClashX.yaml", data: data))
        runPending()
    }

    func importFile(_ result: Result<[URL], Error>) {''')
edit(shell, "    @State private var imported = false", '''    @State private var imported = false
    @State private var yamlDraft = ClashXConfigurationPage.defaultYAML

    private static let defaultYAML = """
    mode: rule
    log-level: error
    ipv6: false
    dns:
      enable: true
      ipv6: false
      enhanced-mode: fake-ip
      default-nameserver:
        - 223.5.5.5
      nameserver:
        - https://dns.alidns.com/dns-query
        - 1.1.1.1
    proxies: []
    proxy-groups:
      - name: 手动选择
        type: select
        proxies:
          - DIRECT
    rules:
      - MATCH,手动选择
    """''')
edit(shell, '                Section("本地配置") {', '''                Section("默认配置") {
                    NavigationLink {
                        Form {
                            Section {
                                TextEditor(text: $yamlDraft)
                                    .font(.system(.body, design: .monospaced))
                                    .textInputAutocapitalization(.never)
                                    .autocorrectionDisabled()
                                    .frame(minHeight: 380)
                                    .accessibilityIdentifier("clashx.default.yaml.editor")
                            } footer: {
                                Text("默认配置仅直连。请粘贴或编辑完整 Mihomo YAML，再保存。")
                            }
                            Section {
                                Button("恢复默认模板") { yamlDraft = Self.defaultYAML }
                                Button("保存并导入配置") {
                                    imported = false
                                    importer.importEditableYAML(yamlDraft)
                                }
                                .disabled(importer.state.isBusy)
                                if importer.state.isBusy {
                                    ProgressView("正在验证配置…")
                                }
                                if case .failed(let message) = importer.state.phase {
                                    Text(message).foregroundStyle(.red)
                                }
                                if imported {
                                    Label("配置已保存", systemImage: "checkmark.circle.fill")
                                        .foregroundStyle(.green)
                                }
                            }
                        }
                        .navigationTitle("编辑配置")
                    } label: {
                        Label("编辑默认配置 / 粘贴 YAML", systemImage: "square.and.pencil")
                    }
                    .accessibilityIdentifier("clashx.default.yaml")
                }
                Section("本地配置") {''')


# Style the real existing configuration/provider links after the prior
# navigation patches have finished, retaining their actions.
edit(shell, 'Label("导入配置 / 配置管理", systemImage: "folder.badge.plus")',
     'clashXSettingsRow("配置管理", icon: "doc.text.fill", color: .indigo)')
edit(shell, 'Label("网络工具", systemImage: "terminal")',
     'clashXSettingsRow("网络工具", icon: "waveform.path", color: .blue)')
p = shell.read_text()
p += """

private func clashXSettingsRow(_ title: String, icon: String, color: Color) -> some View {
    HStack(spacing: 12) {
        Image(systemName: icon)
            .font(.system(size: 15, weight: .semibold))
            .foregroundStyle(color)
            .frame(width: 32, height: 32)
            .background(color.opacity(0.12), in: RoundedRectangle(cornerRadius: 9))
        Text(title).font(.body.weight(.medium)).foregroundStyle(.primary)
        Spacer(minLength: 4)
        Image(systemName: "chevron.right")
            .font(.caption.weight(.semibold)).foregroundStyle(.tertiary)
    }
    .padding(.horizontal, 14)
    .padding(.vertical, 11)
    .contentShape(Rectangle())
}
"""
shell.write_text(p)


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

# The previous UI used purple twice: shell and compact tab host.
p = shell.read_text()
anchor = ".tint(Color(red: 0.62, green: 0.34, blue: 1))"
assert p.count(anchor) == 2
p = p.replace(anchor, ".tint(ClashXMintPalette.selectedInk)")
p = p.replace("Color(uiColor: .secondarySystemGroupedBackground)", "ClashXMintPalette.surface")
p = p.replace("Color(uiColor: .systemGroupedBackground)", "ClashXMintPalette.canvas")
for before, after in [
    ('color: .indigo)', 'color: ClashXMintPalette.selectedInk)'),
    ('color: .blue)', 'color: ClashXMintPalette.start)'),
    ('color: .orange)', 'color: ClashXMintPalette.start)'),
    ('Text(title).font(.body.weight(.medium)).foregroundStyle(.primary)',
     'Text(title).font(.body.weight(.medium)).foregroundStyle(ClashXMintPalette.ink)'),
]:
    p = p.replace(before, after)
# Native configuration form background; no content, action or control changes.
anchor = '            .navigationTitle("导入配置")'
assert p.count(anchor) == 1
p = p.replace(anchor, '            .scrollContentBackground(.hidden)\n            .background(ClashXMintPalette.canvas)\n' + anchor)
shell.write_text(p)

# Preserve proxy card layout, actions and original latency values;
# replace explicit blue selection styles in the upstream card renderer.
p = groups.read_text()
for before, after in [
    ("tab == active ? Color.blue : Color.primary", "tab == active ? ClashXMintPalette.selectedInk : ClashXMintPalette.ink"),
    ("Color.blue.opacity(0.12)", "ClashXMintPalette.selectedFill"),
    ("Color.blue.opacity(0.45)", "ClashXMintPalette.start.opacity(0.45)"),
]:
    assert p.count(before) == 1, before
    p = p.replace(before, after)
groups.write_text(p)

# Source-level checks only; actual iOS rendering is verified by CI.
for token in ("EEF3F2", "FFFFFF", "0F9D8A", "65D6B5", "DDF3EC",
              "0C7C6D", "162022", "6E7D80", "12A38F", "38C6B2", "16A34A", "E1E8E7"):
    assert "0x" + token in accents.read_text()
assert ".tint(Color(red: 0.62" not in shell.read_text()
assert "Color.blue.opacity" not in groups.read_text()
print("MINT_THEME_OK: approved color tokens and shared UI palette installed")
