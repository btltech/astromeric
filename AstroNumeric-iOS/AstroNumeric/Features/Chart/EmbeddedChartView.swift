// EmbeddedChartView.swift
// Embeddable chart view for use within ChartsView tabs

import SwiftUI

/// A chart view designed to be embedded within another view (no NavigationStack)
struct EmbeddedChartView: View {
    @Environment(AppStore.self) private var store
    @State private var viewModel = ChartVM()

    /// Without an exact birth time the rising sign and houses come from noon,
    /// so they are labelled as estimates (as on the website).
    private var anglesEstimated: Bool {
        guard let profile = store.activeProfile else { return false }
        return profile.dataQuality != .full
    }
    
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: Space.md) {
                if viewModel.isLoading {
                    loadingView
                } else if let error = viewModel.error {
                    errorView(error)
                } else if viewModel.hasData {
                    chartContent
                } else {
                    emptyView
                }
            }
            .padding(.horizontal, Space.sm)
            .padding(.vertical, Space.sm)
            .readableContainer()
        }
        .task(id: store.activeProfile?.id) {
            if let profile = store.activeProfile {
                await viewModel.fetchChart(for: profile)
            }
        }
        .refreshable {
            if let profile = store.activeProfile {
                await viewModel.fetchChart(for: profile)
            }
        }
    }
    
    // MARK: - Chart Content
    
    private var chartContent: some View {
        VStack(alignment: .leading, spacing: Space.md) {
            if let profile = store.activeProfile {
                ChartsProfileInfoCard(profile: profile)
            }

            chartStartCard

            bigThreeCard

            placementsSection

            if !keyPoints.isEmpty {
                keyPointsSection
            }

            if !viewModel.aspects.isEmpty {
                aspectsSection
            }

            if !viewModel.houses.isEmpty {
                housesSection
            }
        }
    }

    private var chartStartCard: some View {
        PremiumActionCard(
            title: "section.embeddedChart.0.title".localized,
            subtitle: "section.embeddedChart.0.subtitle".localized,
            icon: "sparkles",
            label: "label.startHere".localized,
            accent: .accentPrimary,
            emphasized: true,
            showsChevron: false
        )
    }
    
    // MARK: - Big Three
    
    private var bigThreeCard: some View {
        CardView(padding: Space.sm, cornerRadius: Radius.md, materialOpacity: 0.04) {
            VStack(alignment: .leading, spacing: Space.sm) {
                PremiumSectionHeader(
                    title: "charts.yourBigThree".localized,
                    subtitle: "section.embeddedChart.1.subtitle".localized
                )
                
                LazyVGrid(columns: [
                    GridItem(.flexible()),
                    GridItem(.flexible()),
                    GridItem(.flexible())
                ], spacing: Space.xs) {
                    ForEach(viewModel.bigThree) { item in
                        ChartAnchorCard(item: item, note: anchorNote(for: item))
                    }
                }

                if anglesEstimated {
                    Text("Rising sign and houses are estimated: no exact birth time, so noon is used.")
                        .font(.caption)
                        .foregroundStyle(Color.textSecondary)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
        }
    }
    
    private func anchorNote(for item: BigThreeItem) -> String? {
        if item.name == "Rising" && anglesEstimated { return "estimated" }
        if item.name == "Moon" && viewModel.moonSignUncertain { return "may differ" }
        return nil
    }

    // MARK: - Placements
    
    private var placementsSection: some View {
        CardView {
            VStack(alignment: .leading, spacing: 12) {
                PremiumSectionHeader(
                title: "charts.planetPositions".localized,
                subtitle: "section.embeddedChart.2.subtitle".localized
            )
                
                ForEach(viewModel.placements) { planet in
                    HStack {
                        Text(planetEmoji(planet.name))
                            .font(.title3)
                        
                        Text(planet.name)
                            .font(.subheadline)
                        
                        Spacer()
                        
                        VStack(alignment: .trailing) {
                            Text(planet.sign)
                                .font(.subheadline.bold())
                                .foregroundStyle(.purple)
                            
                            if let house = planet.house {
                                Text(String(format: "fmt.embeddedChart.0".localized, "\(house)") + (anglesEstimated ? " (est.)" : ""))
                                    .font(.label)
                                    .foregroundStyle(Color.textSecondary)
                            }
                        }
                        
                        if planet.retrograde ?? false {
                            Text("℞")
                                .font(.caption.bold())
                                .foregroundStyle(.orange)
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2)
                                .background(
                                    Capsule()
                                        .fill(Color.orange.opacity(0.2))
                                )
                        }
                    }
                    
                    if planet.id != viewModel.placements.last?.id {
                        Divider()
                    }
                }
            }
        }
    }
    
    // MARK: - Aspects
    
    // MARK: - Key Points

    /// The lunar nodes and Chiron (the Ascendant is already in the Big Three).
    private var keyPoints: [ChartPoint] {
        let wanted = ["north node", "south node", "chiron"]
        return viewModel.chartPoints
            .filter { wanted.contains($0.name.lowercased()) }
            .sorted { wanted.firstIndex(of: $0.name.lowercased())! < wanted.firstIndex(of: $1.name.lowercased())! }
    }

    private func keyPointMeaning(_ name: String) -> String {
        switch name.lowercased() {
        case "north node": return "Where you are growing"
        case "south node": return "What comes easily, and can hold you back"
        case "chiron": return "An old hurt you learn to heal"
        default: return ""
        }
    }

    private var keyPointsSection: some View {
        CardView {
            VStack(alignment: .leading, spacing: 12) {
                PremiumSectionHeader(
                    title: "Key Points",
                    subtitle: "Points in your chart that are not planets."
                )

                ForEach(keyPoints) { point in
                    HStack(alignment: .top) {
                        Text(planetEmoji(point.name))
                            .font(.title3)
                            .frame(width: 28)

                        VStack(alignment: .leading, spacing: 2) {
                            Text(point.name)
                                .font(.subheadline)
                            Text(keyPointMeaning(point.name))
                                .font(.caption)
                                .foregroundStyle(Color.textSecondary)
                        }

                        Spacer()

                        VStack(alignment: .trailing) {
                            Text(point.sign)
                                .font(.subheadline.bold())
                                .foregroundStyle(.purple)
                            if let house = point.house {
                                Text(String(format: "fmt.embeddedChart.0".localized, "\(house)") + (anglesEstimated ? " (est.)" : ""))
                                    .font(.label)
                                    .foregroundStyle(Color.textSecondary)
                            }
                        }
                    }
                    .padding(.vertical, 4)
                }
            }
        }
    }

    private var aspectsSection: some View {
        CardView {
            VStack(alignment: .leading, spacing: 12) {
                PremiumSectionHeader(
                title: "charts.keyAspects".localized,
                subtitle: "section.embeddedChart.3.subtitle".localized
            )
                
                ForEach(Array(viewModel.aspects.prefix(8)), id: \.self) { aspect in
                    HStack {
                        Text(aspectSymbol(aspect.aspectType))
                            .font(.title3)
                            .foregroundStyle(aspectColor(aspect.aspectType))
                        
                        Text("\(aspect.planet1)")
                            .font(.subheadline.weight(.medium))
                        
                        Text(aspect.aspectType.aspectDisplayName)
                            .font(.caption)
                            .foregroundStyle(Color.textSecondary)
                        
                        Text("\(aspect.planet2)")
                            .font(.subheadline.weight(.medium))
                        
                        Spacer()
                        
                        if let orb = aspect.orb {
                            Text(String(format: "%.1f°", orb))
                                .font(.label)
                                .foregroundStyle(Color.textSecondary)
                        }
                    }
                    
                    if aspect != viewModel.aspects.prefix(8).last {
                        Divider()
                    }
                }
            }
        }
    }
    
    // MARK: - Houses
    
    private var housesSection: some View {
        CardView {
            VStack(alignment: .leading, spacing: 12) {
                PremiumSectionHeader(
                title: "section.embeddedChart.4.title".localized,
                subtitle: anglesEstimated
                    ? "Estimated from noon. Add your birth time for exact houses."
                    : "section.embeddedChart.4.subtitle".localized
            )
                
                LazyVGrid(columns: [
                    GridItem(.flexible()),
                    GridItem(.flexible()),
                    GridItem(.flexible())
                ], spacing: 12) {
                    ForEach(viewModel.houses) { house in
                        VStack(spacing: 4) {
                            Text("\(house.house)")
                                .font(.caption2.bold())
                                .foregroundStyle(.white)
                                .frame(width: 24, height: 24)
                                .background(Circle().fill(Color.purple))
                            
                            Text(house.sign)
                                .font(.caption.bold())
                            
                            if let degree = house.degree {
                                // Truncate like the rest of the chart: rounding showed 29.96° as "30°".
                                Text("\(Int(degree))°")
                                    .font(.meta)
                                    .foregroundStyle(Color.textSecondary)
                            }
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 8)
                        .background(
                            RoundedRectangle(cornerRadius: 8)
                                .fill(.ultraThinMaterial)
                        )
                    }
                }
            }
        }
    }
    
    // MARK: - States
    
    private var loadingView: some View {
        VStack(spacing: Space.sm) {
            ProgressView()
                .scaleEffect(1.5)
            Text("common.consultingStars".localized)
                .font(.subheadline)
                .foregroundStyle(Color.textSecondary)
        }
        .frame(maxWidth: .infinity, minHeight: 300)
    }
    
    private func errorView(_ message: String) -> some View {
        CardView {
            VStack(spacing: 12) {
                Image(systemName: "exclamationmark.triangle")
                    .font(.largeTitle)
                    .foregroundStyle(.orange)
                
                Text("error.loadingChart".localized)
                    .font(.headline)
                
                Text(message)
                    .font(.caption)
                    .foregroundStyle(Color.textSecondary)
                    .multilineTextAlignment(.center)
                
                Button("common.retry".localized) {
                    Task {
                        if let profile = store.activeProfile {
                            await viewModel.fetchChart(for: profile)
                        }
                    }
                }
                .buttonStyle(.bordered)
            }
        }
    }
    
    private var emptyView: some View {
        ChartsNoProfileCard(
            title: "charts.createChart".localized,
            subtitle: "charts.addDetailsForChart".localized,
            icon: "sun.and.horizon.fill"
        )
    }
    
    // MARK: - Helpers
    
    private func planetEmoji(_ name: String) -> String {
        switch name.lowercased() {
        case "sun": return "☀️"
        case "moon": return "🌙"
        case "mercury": return "☿️"
        case "venus": return "♀️"
        case "mars": return "♂️"
        case "jupiter": return "♃"
        case "saturn": return "♄"
        case "uranus": return "⛢"
        case "neptune": return "♆"
        case "pluto": return "♇"
        case "north node", "northnode": return "☊"
        case "south node", "southnode": return "☋"
        case "chiron": return "⚷"
        case "ascendant", "rising": return "↑"
        case "midheaven", "mc": return "MC"
        default: return "⭐"
        }
    }
    
    private func aspectSymbol(_ type: String) -> String {
        switch type.lowercased() {
        case "conjunction": return "☌"
        case "opposition": return "☍"
        case "trine": return "△"
        case "square": return "□"
        case "sextile": return "⚹"
        case "quincunx", "inconjunct": return "⚻"
        default: return "●"
        }
    }
    
    private func aspectColor(_ type: String) -> Color {
        switch type.lowercased() {
        case "conjunction": return .yellow
        case "opposition": return .red
        case "trine": return .green
        case "square": return .orange
        case "sextile": return .blue
        default: return .secondary
        }
    }
}

private struct ChartAnchorCard: View {
    let item: BigThreeItem
    var note: String? = nil

    var body: some View {
        VStack(spacing: 8) {
            Text(item.emoji)
                .font(.largeTitle)

            Text(item.name)
                .font(.metadata.weight(.semibold))
                .foregroundStyle(Color.textMuted)

            // One line, shrinking to fit: "Capricorn" was hyphenated across
            // two lines, leaving the three tiles different heights.
            Text(item.sign)
                .font(.cardTitle)
                .foregroundStyle(Color.textPrimary)
                .multilineTextAlignment(.center)
                .lineLimit(1)
                .minimumScaleFactor(0.6)

            if let note {
                Text(note)
                    .font(.caption2)
                    .foregroundStyle(Color.textMuted)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .padding(.vertical, 12)
        .padding(.horizontal, 8)
        .background(
            RoundedRectangle(cornerRadius: Radius.sm)
                .fill(Color.surfaceBase)
                .overlay(
                    RoundedRectangle(cornerRadius: Radius.sm)
                        .stroke(Color.borderSubtle, lineWidth: Stroke.hairline)
                )
        )
    }
}

// MARK: - Preview

#Preview {
    EmbeddedChartView()
        .environment(AppStore.shared)
        .preferredColorScheme(.dark)
}

extension String {
    /// "semi_square" -> "Semi-square": API aspect keys as readable names.
    var aspectDisplayName: String {
        let words = replacingOccurrences(of: "_", with: "-")
        return words.prefix(1).uppercased() + words.dropFirst()
    }
}
