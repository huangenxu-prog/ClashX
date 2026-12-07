import Foundation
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

    @Environment(\.colorScheme) private var scheme
    private let violet = Color(red: 0.62, green: 0.34, blue: 1)
    private let cyan = Color(red: 0.10, green: 0.72, blue: 1)
    private var canvas: Color { scheme == .dark ? Color(red: 0.045, green: 0.045, blue: 0.085) : Color(uiColor: .systemGroupedBackground) }
    private var surface: Color { scheme == .dark ? Color(red: 0.115, green: 0.105, blue: 0.19) : Color(uiColor: .secondarySystemGroupedBackground) }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                HStack {
                    Text("ClashX").font(.largeTitle.bold())
                    Spacer()
                    Button {
                        perform(.performPrimaryAction(connection.primaryAction))
                    } label: {
                        Image(systemName: "power.circle.fill").font(.largeTitle)
                            .foregroundStyle(connection.phase == .connected ? Color.green : violet)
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
                HStack(spacing: 12) {
                        trafficCard("上传", rate: traffic.upload, total: traffic.uploadTotal, samples: traffic.uploadHistory, icon: "arrow.up.circle.fill", color: violet)
                        trafficCard("下载", rate: traffic.download, total: traffic.downloadTotal, samples: traffic.downloadHistory, icon: "arrow.down.circle.fill", color: cyan)
                }
                HStack(spacing: 12) {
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
        .background(canvas.ignoresSafeArea())
        .onReceive(command.$traffic) { traffic = $0 }
        .onReceive(command.$memoryBytes) { memory = $0 }
    }

    private func size(_ bytes: Int64) -> String {
        Foundation.ByteCountFormatter.string(fromByteCount: bytes, countStyle: .binary)
    }

    private func trafficCard(_ title: String, rate: Int64, total: Int64, samples: [Int64], icon: String, color: Color) -> some View {
        card(title, icon: icon) {
            Text(command.isConnected ? size(rate) + "/s" : "—").font(.title2.weight(.medium).monospacedDigit()).foregroundStyle(color).lineLimit(1).minimumScaleFactor(0.6)
            Text(command.isConnected ? size(total) : "—").font(.subheadline.monospacedDigit()).foregroundStyle(.secondary)
            TrafficLineChart(data: command.isConnected ? samples.map { CGFloat($0) } : [], lineColor: color, chartHeight: 76)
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
        .background(surface, in: RoundedRectangle(cornerRadius: 20, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 20).strokeBorder(violet.opacity(scheme == .dark ? 0.22 : 0.10), lineWidth: 1) }
    }
}
