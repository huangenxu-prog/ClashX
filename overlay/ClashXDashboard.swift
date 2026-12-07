import Foundation
import SwiftUI
import ClashClientUI

// Presentation only. All commands, connection state and traffic remain
// supplied by the upstream adapter; this view never starts a tunnel itself.
struct ClashXDashboard: View {
    let connection: ClashHomeConnectionPresentation
    let profileName: String?
    @ObservedObject var command: ClashCommandClient
    let perform: (ClashHomeCommand) -> Void
    let openConnections: () -> Void
    @State private var traffic = ClashTrafficSnapshot()
    @State private var memory: Int64 = 0
    @GestureState private var slide: CGFloat = 0
    @Environment(\.colorScheme) private var scheme

    private let violet = ClashXMintPalette.download
    private let cyan = ClashXMintPalette.upload
    private var canvas: Color { ClashXMintPalette.canvas }
    private var surface: Color { ClashXMintPalette.surface }
    private var connected: Bool { connection.phase == .connected }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                HStack(alignment: .center) {
                    Text("ClashX").font(.system(size: 32, weight: .bold))
                    Spacer()
                    Button { perform(.openProfiles) } label: {
                        Image(systemName: "doc.text")
                            .font(.system(size: 18, weight: .semibold))
                            .frame(width: 44, height: 44)
                            .background(surface, in: Circle())
                    }
                    .accessibilityLabel("配置")
                }
                startCard
                configurationCard
                activityCard
                HStack(spacing: 10) {
                    miniCard("运行状态", icon: "waveform.path", value: connected ? "已连接" : "未连接", color: connected ? ClashXMintPalette.success : ClashXMintPalette.secondary)
                    miniCard("内存", icon: "memorychip", value: command.isConnected && memory > 0 ? size(memory) : "—", color: violet)
                }
                HStack(spacing: 10) {
                    shortcut("代理策略", icon: "square.grid.2x2", color: violet) { perform(.openProxies) }
                    shortcut("连接记录", icon: "list.bullet.rectangle", color: cyan, action: openConnections)
                }
            }
            .buttonStyle(.plain)
            .foregroundStyle(ClashXMintPalette.ink)
            .padding(.horizontal, 16)
            .padding(.top, 8)
            .padding(.bottom, 16)
        }
        .background(canvas.ignoresSafeArea())
        .onReceive(command.$traffic) { traffic = $0 }
        .onReceive(command.$memoryBytes) { memory = $0 }
    }

    private var startCard: some View {
        panel {
            HStack {
                Circle().fill(connected ? ClashXMintPalette.success : ClashXMintPalette.secondary.opacity(0.5))
                    .frame(width: 8, height: 8)
                Text(clash: .copy(connection.title)).font(.subheadline.weight(.medium))
                Spacer()
                Text(connected ? "VPN" : "ClashX")
                    .font(.caption.weight(.semibold)).foregroundStyle(ClashXMintPalette.secondary)
            }
            GeometryReader { geometry in
                let width = max(0, geometry.size.width - 50)
                let x = min(max(0, slide), width)
                ZStack(alignment: .leading) {
                    Capsule().fill(ClashXMintPalette.gradient)
                        .shadow(color: ClashXMintPalette.start.opacity(0.16), radius: 6, x: 0, y: 3)
                    Text(connection.primaryActionTitle ?? connection.title)
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(Color.white)
                        .frame(maxWidth: .infinity)
                        .padding(.horizontal, 48)
                    Image(systemName: "power")
                        .font(.system(size: 19, weight: .semibold))
                        .foregroundStyle(ClashXMintPalette.selectedInk)
                        .frame(width: 44, height: 44)
                        .background(ClashXMintPalette.surface, in: Circle())
                        .overlay { Circle().strokeBorder(ClashXMintPalette.border, lineWidth: 1) }
                        .offset(x: 3 + x)
                }
                .contentShape(Capsule())
                .gesture(DragGesture(minimumDistance: 10)
                    .updating($slide) { value, state, _ in
                        if connection.primaryActionEnabled { state = value.translation.width }
                    }
                    .onEnded { value in
                        if connection.primaryActionEnabled && value.translation.width >= max(30, width * 0.65) {
                            perform(.performPrimaryAction(connection.primaryAction))
                        }
                    })
                .onTapGesture {
                    if connection.primaryActionEnabled { perform(.performPrimaryAction(connection.primaryAction)) }
                }
                .accessibilityElement(children: .ignore)
                .accessibilityLabel(Text(connection.primaryActionTitle ?? connection.title))
                .accessibilityAddTraits(.isButton)
                .accessibilityAction {
                    if connection.primaryActionEnabled { perform(.performPrimaryAction(connection.primaryAction)) }
                }
                .opacity(connection.primaryActionEnabled ? 1 : 0.5)
            }
            .frame(height: 50)
            if let issue = connection.issue {
                Button { perform(issue.kind.lineTapCommand) } label: {
                    Text(clash: issue.text).font(.footnote).foregroundStyle(ClashXMintPalette.secondary)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
        }
    }

    private var configurationCard: some View {
        Button { perform(.openProfiles) } label: {
            panel {
                HStack(spacing: 12) {
                    Image(systemName: "doc.text.fill").foregroundStyle(violet)
                        .frame(width: 34, height: 34)
                        .background(violet.opacity(0.12), in: RoundedRectangle(cornerRadius: 10))
                    VStack(alignment: .leading, spacing: 3) {
                        Text("当前配置").font(.caption).foregroundStyle(ClashXMintPalette.secondary)
                        Text(profileName ?? "选择配置").font(.subheadline.weight(.semibold)).lineLimit(2)
                    }
                    Spacer(minLength: 4)
                    Image(systemName: "chevron.right").font(.caption.weight(.semibold)).foregroundStyle(ClashXMintPalette.secondary)
                }
            }
        }
        .foregroundStyle(ClashXMintPalette.ink)
    }

    private var activityCard: some View {
        panel {
            HStack {
                Label("实时流量", systemImage: "chart.xyaxis.line").font(.headline)
                Spacer()
                Text(command.isConnected ? "实时" : "等待核心连接")
                    .font(.caption).foregroundStyle(ClashXMintPalette.secondary)
            }
            HStack(alignment: .top, spacing: 14) {
                trafficColumn("下载", rate: traffic.download, total: traffic.downloadTotal, samples: traffic.downloadHistory, icon: "arrow.down", color: ClashXMintPalette.download)
                trafficColumn("上传", rate: traffic.upload, total: traffic.uploadTotal, samples: traffic.uploadHistory, icon: "arrow.up", color: ClashXMintPalette.upload)
            }
        }
    }

    private func trafficColumn(_ title: String, rate: Int64, total: Int64, samples: [Int64], icon: String, color: Color) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Label(title, systemImage: icon).font(.caption.weight(.semibold)).foregroundStyle(color)
            Text(command.isConnected ? size(rate) + "/s" : "—")
                .font(.system(.title3, design: .rounded).weight(.semibold).monospacedDigit())
                .lineLimit(1).minimumScaleFactor(0.65)
            TrafficLineChart(data: command.isConnected ? samples.map { CGFloat($0) } : [], lineColor: color, chartHeight: 48)
            Text(command.isConnected ? "累计 " + size(total) : "累计 —")
                .font(.caption).foregroundStyle(ClashXMintPalette.secondary).lineLimit(1).minimumScaleFactor(0.7)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func miniCard(_ title: String, icon: String, value: String, color: Color) -> some View {
        panel {
            Label(title, systemImage: icon).font(.caption).foregroundStyle(ClashXMintPalette.secondary)
            Text(value).font(.system(.headline, design: .rounded)).foregroundStyle(color).lineLimit(1).minimumScaleFactor(0.7)
        }
    }

    private func shortcut(_ title: String, icon: String, color: Color, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            panel {
                HStack {
                    Image(systemName: icon).foregroundStyle(color)
                    Text(title).font(.subheadline.weight(.medium)).lineLimit(1)
                    Spacer(minLength: 0)
                    Image(systemName: "chevron.right").font(.caption2).foregroundStyle(ClashXMintPalette.secondary)
                }
            }
        }
        .foregroundStyle(ClashXMintPalette.ink)
    }

    private func panel<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 10, content: content)
            .padding(14)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(surface, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
            .overlay { RoundedRectangle(cornerRadius: 18, style: .continuous).strokeBorder(ClashXMintPalette.border, lineWidth: 0.8) }
            .shadow(color: ClashXMintPalette.shadow, radius: 5, x: 0, y: 3)
    }

    private func size(_ bytes: Int64) -> String {
        Foundation.ByteCountFormatter.string(fromByteCount: bytes, countStyle: .binary)
    }
}
