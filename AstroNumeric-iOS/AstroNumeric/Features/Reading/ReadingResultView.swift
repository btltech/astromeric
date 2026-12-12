// ReadingResultView.swift
// Display reading results with sections

import SwiftUI

struct ReadingResultView: View {
    let scope: ReadingScope
    let data: PredictionData
    let onRefresh: (() async -> Void)?
    
    @State private var showShareSheet = false
    @State private var showExplanation = false
    @State private var selectedSection: ForecastSection?
    @State private var aiExplanation: String?
    @State private var aiExplanationSource: AIInsightSource = .fallback
    @State private var aiGeneratedAt: Date = Date()
    @State private var isExplaining = false
    @State private var isRevealing = true

    private let api = APIClient.shared
    
    init(scope: ReadingScope = .daily, data: PredictionData, onRefresh: (() async -> Void)? = nil) {
        self.scope = scope
        self.data = data
        self.onRefresh = onRefresh
    }
    
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: Space.md) {
                readingHeroCard

                actionSignalsCard

                if let transits = data.activeTransits, !transits.isEmpty {
                    activeTransitsCard(transits)
                }

                if !readingDrivers.isEmpty {
                    CardView(padding: Space.sm, cornerRadius: Radius.md, materialOpacity: 0.04) {
                        VStack(alignment: .leading, spacing: 14) {
                            HStack {
                                PremiumSectionHeader(
                                    title: "ui.readingResult.3".localized,
                                    subtitle: "ui.readingResult.4".localized
                                )
                                Spacer()
                                FeatureProvenanceBadge(provenance: .calculated, compact: true)
                            }

                            VStack(spacing: 10) {
                                ForEach(readingDrivers) { driver in
                                    readingDriverRow(driver)
                                }
                            }
                        }
                    }
                }

                // Monthly-only: Horoscope Summary + Lucky Numbers
                if scope == .monthly {
                    if let sign = derivedZodiacSign {
                        monthlyHoroscopeSummaryCard(sign: sign)
                            .staggeredReveal(index: 0, isRevealing: isRevealing, baseDelay: 0.05, staggerDelay: 0.08)
                    }

                    monthlyLuckyNumbersCard
                        .staggeredReveal(index: 1, isRevealing: isRevealing, baseDelay: 0.1, staggerDelay: 0.08)
                }

                ForEach(Array(data.sections.enumerated()), id: \.element.id) { index, section in
                    readingSectionCard(section)
                    .staggeredReveal(index: index, isRevealing: isRevealing, baseDelay: 0.1, staggerDelay: 0.08)
                }
                
                SecondaryButton("action.share".localized, icon: "square.and.arrow.up") {
                    showShareSheet = true
                }
                .slideUpReveal(isRevealing: isRevealing, offset: 20, delay: 0.3)
            }
            .padding(.horizontal, Space.sm)
            .padding(.vertical, Space.sm)
            .readableContainer()
        }
        .safeAreaInset(edge: .bottom, spacing: 0) {
            // AI insights need the owner's access code; hidden elsewhere.
            if AIAvailability.shared.isEnabled {
                aiInsightsCard
                    .padding(.horizontal, Space.sm)
                    .padding(.vertical, Space.xs)
                    .background(.ultraThinMaterial)
            }
        }
        .onAppear {
            // Trigger reveal animation
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) {
                isRevealing = false
                HapticManager.notification(.success)
            }
        }
        .sheet(isPresented: $showShareSheet) {
            if let image = ShareCardGenerator.generateImage(for: data) {
                ShareSheet(items: [image, generateShareText()])
            } else {
                ShareSheet(items: [generateShareText()])
            }
        }
        .sheet(isPresented: $showExplanation) {
            if let explanation = aiExplanation {
                AIInsightsSheetView(
                    markdown: explanation,
                    source: aiExplanationSource,
                    generatedAt: aiGeneratedAt,
                    onRegenerate: {
                        Task { await generateFullExplanation(forceRefresh: true) }
                    }
                )
            }
        }
        .refreshable {
            if let onRefresh {
                await onRefresh()
            }
        }
    }

    private var readingHeroCard: some View {
        PremiumHeroCard(
            eyebrow: String(format: "fmt.readingResult.1".localized, "\(data.scope.capitalized)"),
            title: todayHeroTitle,
            bodyText: todayMeaningSummary,
            accent: .accentPrimary,
            chips: summaryChips
        )
    }

    private var actionSignalsCard: some View {
        CardView(padding: Space.sm, cornerRadius: Radius.md, materialOpacity: 0.04) {
            VStack(alignment: .leading, spacing: Space.sm) {
                HStack(alignment: .firstTextBaseline) {
                    Text("ui.readingResult.11".localized)
                        .font(.cardTitle)
                        .foregroundStyle(Color.textPrimary)
                    Spacer()
                    PremiumBadge(text: "ui.readingResult.10".localized, tint: .accentSecondary)
                }

                HStack(alignment: .top, spacing: 12) {
                    insightPill(title: "ui.readingResult.6".localized, body: todayBestMove, color: .positiveGreen)
                    insightPill(title: "ui.readingResult.7".localized, body: todayWatchFor, color: .warningOrange)
                }
            }
        }
    }

    private var aiInsightsCard: some View {
        Button {
            Task { await generateFullExplanation(forceRefresh: false) }
        } label: {
            PremiumActionCard(
                title: "screen.aiInsights".localized,
                subtitle: isExplaining ? "tern.readingResult.0a".localized : "tern.readingResult.0b".localized,
                icon: "sparkles",
                label: "label.advanced".localized,
                accent: .accentSecondary,
                emphasized: false,
                showsChevron: !isExplaining
            )
            .overlay(alignment: .trailing) {
                if isExplaining {
                    ProgressView()
                        .padding(.trailing, Space.sm)
                }
            }
        }
        .buttonStyle(ScaleButtonStyle())
        .disabled(isExplaining)
    }

    private func readingSectionCard(_ section: ForecastSection) -> some View {
        CardView(padding: Space.sm, cornerRadius: Radius.md, materialOpacity: 0.04) {
            VStack(alignment: .leading, spacing: 12) {
                PremiumSectionHeader(title: section.title, subtitle: section.summary)

                if !topTopics(for: section).isEmpty {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("ui.readingResult.5".localized)
                            .font(.caption.weight(.medium))
                            .foregroundStyle(Color.accentPrimary)

                        ForEach(topTopics(for: section), id: \.key) { topic in
                            // Topic values are relative weights, not percentages,
                            // so only their order is shown.
                            Text(displayTopicName(topic.key))
                                .font(.caption)
                        }
                    }
                }

                if !section.embrace.isEmpty {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("ui.readingResult.6".localized)
                            .font(.caption.weight(.medium))
                            .foregroundStyle(Color.positiveGreen)
                        ForEach(section.embrace, id: \.self) { item in
                            Text("• \(item)")
                                .font(.caption)
                        }
                    }
                }

                if !section.avoid.isEmpty {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("ui.readingResult.7".localized)
                            .font(.caption.weight(.medium))
                            .foregroundStyle(Color.warningOrange)
                        ForEach(section.avoid, id: \.self) { item in
                            Text("• \(item)")
                                .font(.caption)
                        }
                    }
                }
            }
        }
    }

    private func activeTransitsCard(_ transits: [ActiveTransit]) -> some View {
        CardView(padding: Space.sm, cornerRadius: Radius.md, materialOpacity: 0.04) {
            VStack(alignment: .leading, spacing: 10) {
                HStack {
                    Text("🌌")
                        .font(.title3)
                    VStack(alignment: .leading, spacing: 2) {
                        Text("Active Transits")
                            .font(.headline)
                        Text("Today's sky to your natal chart")
                            .font(.caption)
                            .foregroundStyle(Color.textSecondary)
                    }
                    Spacer()
                    FeatureProvenanceBadge(provenance: .calculated, compact: true)
                }

                Divider()

                ForEach(transits) { transit in
                    HStack(spacing: 10) {
                        Text(transit.aspectSymbol)
                            .font(.title3)
                            .frame(width: 28)
                        VStack(alignment: .leading, spacing: 2) {
                            Text("\(transit.transitPlanet) \(transit.aspect) \(transit.natalPlanet)")
                                .font(.subheadline.weight(.medium))
                                .foregroundStyle(Color.textPrimary)
                            Text("Orb \(String(format: "%.1f", transit.orb))°")
                                .font(.caption)
                                .foregroundStyle(Color.textSecondary)
                        }
                        Spacer()
                    }
                }
            }
        }
    }

    private func insightPill(title: String, body: String, color: Color) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(title)
                .font(.caption.weight(.semibold))
                .foregroundStyle(color)
            Text(body)
                .font(.caption)
                .foregroundStyle(Color.textSecondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(color.opacity(0.08))
        .clipShape(RoundedRectangle(cornerRadius: 14))
    }

    private var todayHeroTitle: String {
        if let firstSection = data.sections.first?.title, !firstSection.isEmpty {
            return firstSection
        }

        return "ui.readingResult.2".localized
    }

    private var summaryChips: [String] {
        var chips: [String] = [data.date, "\("ui.readingResult.0".localized): \(String(format: "%.1f", data.overallScore))/10"]

        if let personalDayNumber {
            chips.append("\("numerology.personalDay".localized) \(personalDayNumber)")
        } else if let theme = strongestThemes(limit: 1).first {
            chips.append(theme)
        }

        return chips
    }

    // MARK: - Monthly Zodiac Helpers

    private var derivedZodiacSign: ZodiacSign? {
        guard let dob = data.profile?.dateOfBirth else { return nil }
        return ZodiacSign.from(dateOfBirth: dob)
    }

    private var readingDrivers: [ReadingDriver] {
        var drivers: [ReadingDriver] = []

        if let sign = derivedZodiacSign {
            drivers.append(
                ReadingDriver(
                    title: "Birth Signature",
                    detail: "\(sign.emoji) \(sign.displayName) sun with \(sign.element.lowercased()) \(sign.modality.lowercased()) emphasis."
                )
            )
        }

        if let personalDay = personalDayNumber {
            drivers.append(
                ReadingDriver(
                    title: "Personal Day",
                    detail: "\(personalDay) - \(personalDayDescription(for: personalDay))"
                )
            )
        }

        let themes = strongestThemes(limit: 2)
        if !themes.isEmpty {
            drivers.append(
                ReadingDriver(
                    title: "Top Forecast Themes",
                    detail: themes.joined(separator: " + ")
                )
            )
        }

        drivers.append(
            ReadingDriver(
                title: "Delivery Style",
                detail: "\(AppStore.shared.readingTone.label) - \(AppStore.shared.readingTone.framingDescription)"
            )
        )

        return drivers
    }

    private var personalDayNumber: Int? {
        guard let profile = data.profile,
              let readingDate = parsedReadingDate,
              let birthMonthDay = birthMonthDay(from: profile.dateOfBirth)
        else { return nil }

        let tz = TimeZone(identifier: profile.timezone ?? "") ?? TimeZone(identifier: "UTC")!
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = tz

        let components = calendar.dateComponents([.year, .month, .day], from: readingDate)
        guard let year = components.year,
              let month = components.month,
              let day = components.day
        else { return nil }

        let personalYear = reduceNumber(birthMonthDay.month + birthMonthDay.day + year)
        let personalMonth = reduceNumber(personalYear + month)
        return reduceNumber(personalMonth + day)
    }

    private var derivedPersonalYear: Int? {
        guard let profile = data.profile,
              let readingDate = parsedReadingDate,
              let birthMonthDay = birthMonthDay(from: profile.dateOfBirth)
        else { return nil }

        let tz = TimeZone(identifier: profile.timezone ?? "") ?? TimeZone(identifier: "UTC")!
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = tz

        guard let year = calendar.dateComponents([.year], from: readingDate).year else { return nil }
        return reduceNumber(birthMonthDay.month + birthMonthDay.day + year)
    }

    private var derivedPersonalMonth: Int? {
        guard let personalYear = derivedPersonalYear,
              let readingDate = parsedReadingDate
        else { return nil }

        let tzId = data.profile?.timezone ?? "UTC"
        let tz = TimeZone(identifier: tzId) ?? TimeZone(identifier: "UTC")!
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = tz
        guard let month = calendar.dateComponents([.month], from: readingDate).month else { return nil }
        return reduceNumber(personalYear + month)
    }

    private var todayMeaningSummary: String {
        // Daily scope: Personal Day number overrides generic API summary
        if scope == .daily, let day = personalDayNumber {
            let personalYear = derivedPersonalYear ?? 0
            let personalMonth = derivedPersonalMonth ?? 0
            let guidance = HomeVM.buildCycleGuidance(day: day, month: personalMonth, year: personalYear)
            if !guidance.isEmpty { return guidance }
        }

        if let firstSection = data.sections.first {
            return firstSection.summary
        }

        return "Today is less about doing everything and more about acting on the strongest signal in your chart."
    }

    private var todayBestMove: String {
        data.sections.lazy.flatMap(\ .embrace).first ?? "Choose one meaningful action and follow through on it before the day gets noisy."
    }

    private var todayWatchFor: String {
        data.sections.lazy.flatMap(\ .avoid).first ?? "Overcommitting or splitting your attention across too many priorities."
    }

    /// The reading's calendar date, as midnight in the profile's time zone.
    /// The numbers below read the date back in that same zone; parsing it in
    /// the phone's zone instead could land on the day before.
    private var parsedReadingDate: Date? {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.timeZone = TimeZone(identifier: data.profile?.timezone ?? "") ?? TimeZone(identifier: "UTC")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.date(from: String(data.date.prefix(10)))
    }

    private func monthlyHoroscopeSummaryCard(sign: ZodiacSign) -> some View {
        CardView {
            VStack(alignment: .leading, spacing: 14) {
                // Header
                HStack(spacing: 10) {
                    ZStack {
                        Circle()
                            .fill(Color.accentPrimary.opacity(0.18))
                            .frame(width: 48, height: 48)
                        Text(sign.emoji)
                            .font(.system(.title2))
                    }

                    VStack(alignment: .leading, spacing: 2) {
                        Text(String(format: "fmt.readingResult.0".localized, "\(sign.displayName)"))
                            .font(.headline)
                        Text(sign.element)
                            .font(.caption)
                            .foregroundStyle(Color.textSecondary)
                    }
                    Spacer()
                }

                Divider()
                    .background(Color.borderSubtle)

                // Narrative built from reading sections
                VStack(alignment: .leading, spacing: 8) {
                    Text(monthlyNarrative(sign: sign))
                        .font(.subheadline)
                        .foregroundStyle(.primary)
                        .lineSpacing(5)
                }

                // Key themes pills
                if !data.sections.isEmpty {
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 8) {
                            ForEach(data.sections.prefix(4), id: \.id) { section in
                                Text(section.title)
                                    .font(.caption.weight(.medium))
                                    .padding(.horizontal, 12)
                                    .padding(.vertical, 6)
                                    .background(Color.accentPrimary.opacity(0.15))
                                    .foregroundStyle(Color.accentPrimary)
                                    .clipShape(Capsule())
                            }
                        }
                    }
                }
            }
        }
    }

    private func monthlyNarrative(sign: ZodiacSign) -> String {
        let cal = Calendar.current
        let monthName = DateFormatter().monthSymbols[cal.component(.month, from: Date()) - 1]
        let year = cal.component(.year, from: Date())

        let topSection = data.sections.first?.summary ?? "a period of reflection and growth"
        let secondSection = data.sections.dropFirst().first?.summary ?? ""

        var narrative = "For \(monthName) \(year), \(sign.displayName) enters a \(sign.modality.lowercased()) phase shaped by \(sign.element.components(separatedBy: " ").first?.lowercased() ?? "cosmic") energy. "
        narrative += topSection
        if !secondSection.isEmpty {
            narrative += " " + secondSection
        }
        narrative += " This is a time to honour your natural gifts while staying open to what the cosmos is activating."
        return narrative
    }

    private func readingDriverRow(_ driver: ReadingDriver) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(driver.title)
                .font(.caption.weight(.semibold))
                .foregroundStyle(Color.textSecondary)

            Text(driver.detail)
                .font(.subheadline.weight(.medium))
                .foregroundStyle(.primary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(
            RoundedRectangle(cornerRadius: 12)
                .fill(Color.surfaceElevated)
        )
    }

    private func topTopics(for section: ForecastSection, limit: Int = 3) -> [(key: String, value: Float)] {
        section.topics
            .sorted { $0.value > $1.value }
            .prefix(limit)
            .map { ($0.key, $0.value) }
    }

    private func strongestThemes(limit: Int) -> [String] {
        let themeTotals = data.sections.reduce(into: [String: Float]()) { partialResult, section in
            for (topic, weight) in section.topics {
                partialResult[topic, default: 0] += weight
            }
        }

        return themeTotals
            .sorted { $0.value > $1.value }
            .prefix(limit)
            .map { displayTopicName($0.key) }
    }

    private func displayTopicName(_ key: String) -> String {
        key
            .replacingOccurrences(of: "_", with: " ")
            .localizedCapitalized
    }

    private func birthMonthDay(from dateOfBirth: String) -> (month: Int, day: Int)? {
        let parts = dateOfBirth.split(separator: "-")
        guard parts.count == 3,
              let month = Int(parts[1]),
              let day = Int(parts[2]) else {
            return nil
        }

        return (month, day)
    }

    private func reduceNumber(_ number: Int) -> Int {
        var value = number
        while value > 9 {
            var sum = 0
            var remainder = value
            while remainder > 0 {
                sum += remainder % 10
                remainder /= 10
            }
            value = sum
        }
        return value
    }

    private func personalDayDescription(for number: Int) -> String {
        switch number {
        case 1: return "New starts and independent moves."
        case 2: return "Partnership, patience, and emotional reading."
        case 3: return "Expression, visibility, and creative flow."
        case 4: return "Structure, systems, and practical follow-through."
        case 5: return "Movement, experimentation, and change."
        case 6: return "Care, duty, and relationship maintenance."
        case 7: return "Reflection, analysis, and inner work."
        case 8: return "Power, execution, and material traction."
        case 9: return "Completion, release, and bigger-picture thinking."
        default: return "Numerology context is still loading."
        }
    }

    private var monthlyLuckyNumbersCard: some View {
        let cal = Calendar.current
        let month = cal.component(.month, from: Date())
        let year = cal.component(.year, from: Date())
        let dob = data.profile?.dateOfBirth ?? ""
        let numbers = dob.isEmpty
            ? [3, 6, 9, 12, 21]
            : ZodiacSign.monthlyLuckyNumbers(dateOfBirth: dob, month: month, year: year)

        return CardView {
            VStack(spacing: 12) {
                HStack {
                    Text("🍀")
                        .font(.title)
                    Text("ui.readingResult.8".localized)
                        .font(.headline)
                    Spacer()
                }

                HStack(spacing: 10) {
                    ForEach(numbers.prefix(5), id: \.self) { number in
                        ZStack {
                            Circle()
                                .fill(
                                    LinearGradient(
                                        colors: [Color.positiveGreen.opacity(0.3), Color.cosmicBlue.opacity(0.2)],
                                        startPoint: .topLeading,
                                        endPoint: .bottomTrailing
                                    )
                                )
                                .frame(width: 52, height: 52)
                            Text("\(number)")
                                .font(.title3.bold())
                                .foregroundStyle(Color.positiveGreen)
                        }
                    }
                }

                Text("ui.readingResult.9".localized)
                    .font(.caption)
                    .foregroundStyle(Color.textSecondary)
                    .multilineTextAlignment(.center)
            }
        }
    }
    
    // MARK: - AI Explanation Generator
    
    @MainActor
    private func generateFullExplanation(forceRefresh: Bool) async {
        isExplaining = true
        defer { isExplaining = false }
        
        // Simulate brief delay for UX
        try? await Task.sleep(nanoseconds: 300_000_000)
        
        // 1) Try real backend AI explain (if available / user is authed)
        let request = AIExplainRequest(
            scope: data.scope,
            headline: "Overall Energy: \(String(format: "%.1f", data.overallScore))/10",
            theme: nil,
            sections: data.sections.map { section in
                var highlights: [String] = [section.summary]
                if let first = section.embrace.first, !first.isEmpty { highlights.append("Do: \(first)") }
                if let first = section.avoid.first, !first.isEmpty { highlights.append("Avoid: \(first)") }
                return SectionSummary(title: section.title, highlights: highlights)
            },
            numerologySummary: nil
        )

        do {
            let response: V2ApiResponse<AIExplainResponse> = try await api.fetch(
                .aiExplain(reading: request),
                cachePolicy: forceRefresh ? .networkOnly : .cacheFirst
            )
            aiExplanation = response.data.summary
            aiExplanationSource = AIInsightSource(provider: response.data.provider)
            aiGeneratedAt = Date()
        } catch {
            // 2) Fallback: local structured explanation
            let score = String(format: "%.1f", data.overallScore)
            let strongestSections = data.sections.prefix(3)

            var explanation = "## TL;DR\n\n"
            explanation += "Your overall energy today is **\(score)/10**. Pick **one main focus**, keep it simple, and follow through.\n\n"
            explanation += "---\n\n"
            explanation += "## Key takeaways\n"
            explanation += "- Date: **\(data.date)**\n"
            explanation += "- Overall energy: **\(score)/10**\n\n"
            explanation += "---\n\n"
            explanation += "## What this means\n\n"
            for section in strongestSections {
                explanation += "### \(section.title)\n"
                explanation += "\(section.summary)\n\n"

                if let embrace = section.embrace.first, !embrace.isEmpty {
                    explanation += "- ✅ Do: **\(embrace)**\n"
                }
                if let avoid = section.avoid.first, !avoid.isEmpty {
                    explanation += "- ⚠️ Avoid: **\(avoid)**\n"
                }
                explanation += "\n"
            }
            explanation += "---\n\n"
            explanation += "## Practical tip (10 minutes)\n\n"
            explanation += "Choose one section above and take a *small* action today. If you’re unsure, do a 10‑minute reset: water + a short walk + write one priority."
            aiExplanation = explanation
            aiExplanationSource = .fallback
            aiGeneratedAt = Date()
        }

        HapticManager.notification(.success)
        showExplanation = true
    }
    
    private func generateShareText() -> String {
        var text = "✨ My \(data.scope.capitalized) Reading\n\n"
        text += "Overall Score: \(String(format: "%.1f", data.overallScore))/10\n"
        text += "\n— Generated by AstroNumeric"
        return text
    }
}

private struct ReadingDriver: Identifiable {
    let id = UUID()
    let title: String
    let detail: String
}

// MARK: - Share Sheet

struct ShareSheet: UIViewControllerRepresentable {
    let items: [Any]
    
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    
    func updateUIViewController(_ uiViewController: UIActivityViewController, context: Context) {}
}

// MARK: - AI Insights Sheet (inline to ensure SwiftPM/Xcode picks it up)

enum AIInsightSource: String {
    case ai = "AI"
    case structured = "Structured"
    case fallback = "Offline"

    init(provider: String?) {
        switch provider {
        case "gemini-flash", "gemini", "nvidia":
            self = .ai
        case "deterministic", "fallback":
            self = .structured
        default:
            self = .fallback
        }
    }
}

struct AIInsightsSheetView: View {
    let markdown: String
    let source: AIInsightSource
    let generatedAt: Date
    let onRegenerate: () -> Void

    @Environment(\.dismiss) private var dismiss
    @State private var showShareSheet = false
    @State private var shareItems: [Any] = []
    @State private var expandAll = false
    @State private var isRegenerating = false
    @State private var showCopied = false

    private var parsed: ParsedMarkdownDoc {
        ParsedMarkdownDoc(markdown)
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    headerRow

                    // The parent's spinner is hidden behind this sheet, so
                    // show the regeneration here.
                    if isRegenerating {
                        HStack(spacing: 10) {
                            ProgressView()
                            Text("Writing a fresh explanation…")
                                .font(.subheadline.weight(.medium))
                                .foregroundStyle(Color.textSecondary)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 8)
                        .accessibilityElement(children: .combine)
                        .transition(.opacity)
                    }

                    VStack(alignment: .leading, spacing: 14) {
                        if let tldr = parsed.tldr, !tldr.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                            tldrBox(tldr)
                        }

                        ForEach(parsed.sections) { section in
                            CardView {
                                DisclosureGroup(isExpanded: bindingForSection(section)) {
                                    markdownBlock(section.body)
                                        .padding(.top, 6)
                                } label: {
                                    Text(section.title)
                                        .font(.headline)
                                }
                            }
                        }
                    }
                    .opacity(isRegenerating ? 0.4 : 1)
                }
                .padding()
                .animation(.easeInOut(duration: 0.2), value: isRegenerating)
            }
            .overlay(alignment: .bottom) {
                if showCopied {
                    Label("Copied", systemImage: "checkmark.circle.fill")
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(Color.textPrimary)
                        .padding(.horizontal, 16)
                        .padding(.vertical, 10)
                        .background(Capsule().fill(Color.surfaceBase))
                        .overlay(Capsule().stroke(Color.borderSubtle, lineWidth: Stroke.hairline))
                        .padding(.bottom, Space.md)
                        .transition(.move(edge: .bottom).combined(with: .opacity))
                        .accessibilityHidden(true)
                }
            }
            // Every caller stamps a new generatedAt when it finishes, whether
            // the AI answered or it fell back, so that ends the spinner.
            .onChange(of: generatedAt) { _, _ in
                isRegenerating = false
            }
            .navigationTitle("screen.aiInsights".localized)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("action.done".localized) { dismiss() }
                }

                ToolbarItemGroup(placement: .topBarTrailing) {
                    Button {
                        expandAll.toggle()
                    } label: {
                        Image(systemName: expandAll ? "tern.readingResult.1a".localized : "tern.readingResult.1b".localized)
                            .frame(width: 44, height: 44)
                            .contentShape(Rectangle())
                    }
                    .accessibilityLabel(expandAll ? "tern.readingResult.2a".localized : "tern.readingResult.2b".localized)

                    Button {
                        copyToClipboard(parsed.copyText)
                        HapticManager.notification(.success)
                        flashCopied()
                    } label: {
                        Image(systemName: showCopied ? "checkmark" : "doc.on.doc")
                            .foregroundStyle(showCopied ? Color.positiveGreen : Color.accentColor)
                            .frame(width: 44, height: 44)
                            .contentShape(Rectangle())
                    }
                    .accessibilityLabel(showCopied ? "Copied" : "Copy")

                    Button {
                        shareItems = [parsed.copyText]
                        showShareSheet = true
                    } label: {
                        Image(systemName: "square.and.arrow.up")
                            .frame(width: 44, height: 44)
                            .contentShape(Rectangle())
                    }
                    .accessibilityLabel("Share")

                    Button {
                        isRegenerating = true
                        onRegenerate()
                        Task { @MainActor in
                            // Don't leave the spinner up if the caller never
                            // reports back.
                            try? await Task.sleep(for: .seconds(45))
                            isRegenerating = false
                        }
                    } label: {
                        Group {
                            if isRegenerating {
                                ProgressView()
                            } else {
                                Image(systemName: "arrow.clockwise")
                            }
                        }
                        .frame(width: 44, height: 44)
                        .contentShape(Rectangle())
                    }
                    .disabled(isRegenerating)
                    .accessibilityLabel(isRegenerating ? "Regenerating" : "Regenerate")
                }
            }
            .sheet(isPresented: $showShareSheet) {
                ShareSheet(items: shareItems)
            }
        }
        .presentationDetents([.medium, .large])
    }

    private var headerRow: some View {
        HStack(spacing: 10) {
            Text(source.rawValue)
                .font(.caption.weight(.semibold))
                .padding(.horizontal, 10)
                .padding(.vertical, 6)
                .background(
                    Capsule().fill(source == .ai ? Color.accentPrimary.opacity(0.18) : Color.borderSubtle)
                )
                .foregroundStyle(source == .ai ? Color.accentPrimary : Color.textSecondary)

            Text(relativeTime(generatedAt))
                .font(.caption)
                .foregroundStyle(Color.textSecondary)

            Spacer()

            PremiumSectionHeader(
                title: "section.readingResult.0.title".localized,
                subtitle: "section.readingResult.0.subtitle".localized
            )
        }
    }

    private func tldrBox(_ text: String) -> some View {
        VStack(spacing: 8) {
            Text("ui.readingResult.10".localized)
                .font(.caption.weight(.bold))
                .foregroundStyle(Color.accentPrimary)

            Text(text)
                .font(.subheadline)
                .multilineTextAlignment(.center)
                .foregroundStyle(.primary)
        }
        .padding()
        .frame(maxWidth: .infinity)
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(
                    LinearGradient(
                        colors: [
                            Color.accentPrimary.opacity(0.2),
                            Color.accentPrimary.opacity(0.1),
                        ],
                        startPoint: .topLeading,
                        endPoint: .bottomTrailing
                    )
                )
        )
        .overlay(
            RoundedRectangle(cornerRadius: 16)
                .strokeBorder(Color.accentPrimary.opacity(0.3), lineWidth: 1)
        )
        .overlay(alignment: .topLeading) {
            Text("ui.readingResult.11".localized)
                .font(.system(.caption2, design: .monospaced)).fontWeight(.bold)
                .foregroundStyle(Color.accentPrimary.opacity(0.7))
                .padding(.horizontal, 10)
                .padding(.vertical, 6)
        }
    }

    private func markdownBlock(_ text: String) -> some View {
        Group {
            if let attributed = try? AttributedString(markdown: text) {
                Text(attributed)
            } else {
                Text(text)
            }
        }
        .font(.callout)
        .lineSpacing(6)
        .textSelection(.enabled)
    }

    private func bindingForSection(_ section: ParsedMarkdownSection) -> Binding<Bool> {
        Binding(
            get: { expandAll || section.isExpandedByDefault },
            set: { _ in }
        )
    }

    private func copyToClipboard(_ text: String) {
        UIPasteboard.general.string = text
    }

    private func flashCopied() {
        UIAccessibility.post(notification: .announcement, argument: "Copied")
        withAnimation(.spring(response: 0.3)) { showCopied = true }
        Task { @MainActor in
            try? await Task.sleep(for: .seconds(1.5))
            withAnimation(.easeOut(duration: 0.2)) { showCopied = false }
        }
    }

    private func relativeTime(_ date: Date) -> String {
        let formatter = RelativeDateTimeFormatter()
        formatter.unitsStyle = .short
        return formatter.localizedString(for: date, relativeTo: Date())
    }
}

// MARK: - Markdown parsing (lightweight)

struct ParsedMarkdownSection: Identifiable {
    let id = UUID()
    let title: String
    let body: String
    let isExpandedByDefault: Bool
}

struct ParsedMarkdownDoc {
    let tldr: String?
    let sections: [ParsedMarkdownSection]
    let copyText: String

    init(_ markdown: String) {
        self.copyText = markdown

        let normalized = markdown.replacingOccurrences(of: "\r\n", with: "\n")
        let parts = normalized.components(separatedBy: "\n## ")

        var sections: [ParsedMarkdownSection] = []
        var foundTLDR: String? = nil

        for (idx, raw) in parts.enumerated() {
            let chunk = idx == 0 ? raw : "## " + raw
            guard let headingRange = chunk.range(of: "## ") else {
                continue
            }

            let afterHeading = chunk[headingRange.upperBound...]
            let lines = afterHeading.components(separatedBy: "\n")
            let title = lines.first?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
            let body = lines.dropFirst().joined(separator: "\n").trimmingCharacters(in: .whitespacesAndNewlines)

            if title.lowercased().hasPrefix("tl;dr") {
                foundTLDR = body
                continue
            }

            if !title.isEmpty {
                sections.append(
                    ParsedMarkdownSection(
                        title: title,
                        body: body,
                        isExpandedByDefault: title.lowercased().contains("practical") || title.lowercased().contains("tip") || title.lowercased().contains("key") || title.lowercased().contains("means")
                    )
                )
            }
        }

        if sections.isEmpty {
            sections = [
                ParsedMarkdownSection(title: "Full explanation", body: markdown, isExpandedByDefault: true)
            ]
        }

        self.tldr = foundTLDR
        self.sections = sections
    }
}

// MARK: - Preview

#Preview {
    ScrollView {
        ReadingResultView(
            scope: .daily,
            data: PredictionData(
                profile: nil,
                scope: "daily",
                date: "2024-01-15",
                sections: [
                    ForecastSection(title: "Love", summary: "Good day for connections", topics: ["love": 8.5], avoid: [], embrace: ["Open communication"]),
                    ForecastSection(title: "Career", summary: "Focus on planning", topics: ["career": 7.2], avoid: ["Hasty decisions"], embrace: [])
                ],
                overallScore: 7.8,
                generatedAt: "2024-01-15T10:00:00Z"
            )
        )
    }
    .background(Color.black)
    .preferredColorScheme(.dark)
}
