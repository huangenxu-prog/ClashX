import SwiftUI
import ClashClientUI

struct ClashXDashboard: View {
    let connection: ClashHomeConnectionPresentation
    let profileName: String?
    let command: ClashCommandClient
    let perform: (ClashHomeCommand) -> Void
    let openConnections: () -> Void
    @State private var traffic = ClashTrafficSnapshot()
    @State private var memory: Int64 = 0

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                HStack {
                    Text("仪表盘").font(.largeTitle.bold())
                    Spacer()
                    Button {
                        perform(.performPrimaryAction(connection.primaryAction))
                    } label: {
                        Image(systemName: "power.circle.fill").font(.largeTitle)
                            .foregroundStyle(connection.phase == .connected ? Color.green : Color.accentColor)
                    }
                    .disabled(!connection.primaryActionEnabled)
                    .accessibilityLabel(Text(connection.primaryActionTitle ?? connection.title))
                }
                Button { perform(.openProfiles) } label: {
                    card("配置") {
                        HStack {
                            Text(profileName ?? "选择配置")
                            Spacer()
                            Image(systemName: "chevron.up.chevron.down")
                        }
                    }
                }
                card("状态") {
                    HStack {
                        Text(clash: .copy(connection.title))
                        Spacer()
                        if command.isConnected && memory > 0 {
                            Text(size(memory)).monospacedDigit()
                        }
                    }
                    if let issue = connection.issue {
                        Button { perform(issue.kind.lineTapCommand) } label: { Text(clash: issue.text) }
                    }
                }
                if command.isConnected {
                    HStack(spacing: 16) {
                        trafficCard("上传", rate: traffic.upload, total: traffic.uploadTotal, samples: traffic.uploadHistory, icon: "arrow.up.circle.fill")
                        trafficCard("下载", rate: traffic.download, total: traffic.downloadTotal, samples: traffic.downloadHistory, icon: "arrow.down.circle.fill")
                    }
                }
                HStack(spacing: 16) {
                    Button { perform(.openProxies) } label: {
                        card("策略组") { Image(systemName: "rectangle.3.group.fill") }
                    }
                    Button(action: openConnections) {
                        card("连接") { Image(systemName: "list.bullet.rectangle.portrait.fill") }
                    }
                }
            }
            .buttonStyle(.plain)
            .padding()
        }
        .background(Color(uiColor: .systemGroupedBackground).ignoresSafeArea())
        .onReceive(command.$traffic) { traffic = $0 }
        .onReceive(command.$memoryBytes) { memory = $0 }
    }

    private func size(_ bytes: Int64) -> String {
        ByteCountFormatter.string(fromByteCount: bytes, countStyle: .binary)
    }

    private func trafficCard(_ title: String, rate: Int64, total: Int64, samples: [Int64], icon: String) -> some View {
        card(title, icon: icon) {
            Text(size(rate) + "/s").font(.title2.weight(.medium).monospacedDigit())
            Text(size(total)).font(.subheadline.monospacedDigit()).foregroundStyle(.secondary)
            TrafficLineChart(data: samples.map { CGFloat($0) })
        }
    }

    private func card<Content: View>(_ title: String, icon: String? = nil, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            if let icon { Label(title, systemImage: icon).font(.headline) }
            else { Text(title).font(.headline) }
            content()
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(uiColor: .secondarySystemGroupedBackground),
                    in: RoundedRectangle(cornerRadius: 16, style: .continuous))
    }
}
