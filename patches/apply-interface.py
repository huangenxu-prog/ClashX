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
edit(app / "AppArchitecture/AppNavigation.swift", "    case home\n", "    case home\n    case logs\n")
edit(shell, "case .activity, .utilities: .utilities", "case .activity: .logs\n        case .utilities: .utilities")
edit(shell, "case .home: .home\n", "case .home: .home\n        case .logs: .activity\n")
p = shell.read_text()
start = p.index("            .tabItem {", p.index("TabView(selection: appTabSelection)"))
end = p.index("            .tag(AppTab.home)", start)
edit(shell, p[start:end], '            .tabItem { Label("仪表盘", systemImage: "text.and.command.macwindow") }\n')
edit(shell, "            .tag(AppTab.home)", """            .tag(AppTab.home)

            ClashFeatureNavigationContainer {
                GoldenFlowUtilitiesDestinationAdapter(
                    vpn: vpn, command: command, connections: connections,
                    networkQuality: networkQuality, stun: stun, proxyShare: proxyShare,
                    destination: .logs, activityLens: $clashXLogLens,
                    usesRegularDetailLayout: false, profiles: profiles)
            }
            .tabItem { Label("日志", systemImage: "list.bullet.rectangle") }
            .tag(AppTab.logs)""")
edit(shell, "    @State private var activityLens:", "    @State private var clashXLogLens: ClashActivityLens = .logs\n    @State private var activityLens:")
edit(shell, 'Label("Utilities", systemImage: ClashSymbol.briefcaseCircleFill.name)', 'Label("工具", systemImage: "terminal.fill")')
edit(shell, 'Label("More", systemImage: ClashSymbol.ellipsisCircleFill.name)', 'Label("设置", systemImage: "gear.circle.fill")')

groups = ui / "ClashProxiesSystemList.swift"
p = groups.read_text()
start = p.index("        ForEach(memberOrder(group))")
end = p.index("        if !group.hasEveryMember", start)
rows = p[start:end].rstrip()
edit(groups, p[start:end], """        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
""" + "\n".join("    " + line for line in rows.splitlines()) + """
        }
        .buttonStyle(.borderless)
""")
groups = ui / "ClashProxiesView.swift"
edit(groups, "        let initialExpanded = ClashProxyBrowsing", "        let requestedExpansion = ClashProxyBrowsing")
edit(groups, "        let initialOrderingGroupNames", """        let selectors = snapshot.proxies.groups.filter { $0.type.lowercased() == "selector" }.map(\\.name)
        let initialExpanded = requestedExpansion.union(selectors)
        let initialOrderingGroupNames""")
edit(groups, "    @State private var gridColumnCount = 2", "    @State private var initializedSelectorGroups = false\n    @State private var gridColumnCount = 2")
edit(groups, "                applyInitialDestination()", """                initializeSelectorGroups()
                applyInitialDestination()""")
edit(groups, "            .task(id: ProxyIndexPreparationKey(", """            .onChange(of: snapshot.proxies.groups.map(\\.name)) { _ in initializeSelectorGroups() }
            .task(id: ProxyIndexPreparationKey(""")
edit(groups, "    private func applyInitialDestination() {", """    private func initializeSelectorGroups() {
        guard !initializedSelectorGroups, !snapshot.proxies.groups.isEmpty else { return }
        initializedSelectorGroups = true
        expanded.formUnion(snapshot.proxies.groups.filter { $0.type.lowercased() == "selector" }.map(\\.name))
    }

    private func applyInitialDestination() {""")
