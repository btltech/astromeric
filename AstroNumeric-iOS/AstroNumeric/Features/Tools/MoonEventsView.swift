// MoonEventsView.swift
// Upcoming moon events

import SwiftUI

struct MoonEventsView: View {
    @State private var events: [UpcomingMoonEvent] = []
    @State private var isLoading = false
    @State private var error: String?

    /// "2026-12-24" → "Thu, Dec 24". The day is a calendar date, so it is
    /// read and shown in UTC to avoid shifting it by the phone's time zone.
    static func friendlyDate(_ raw: String) -> String {
        let parser = DateFormatter()
        parser.locale = Locale(identifier: "en_US_POSIX")
        parser.timeZone = TimeZone(identifier: "UTC")
        parser.dateFormat = "yyyy-MM-dd"
        guard let date = parser.date(from: String(raw.prefix(10))) else { return raw }
        let out = DateFormatter()
        out.timeZone = TimeZone(identifier: "UTC")
        out.setLocalizedDateFormatFromTemplate("EEE MMM d")
        return out.string(from: date)
    }

    var body: some View {
        // Pushed onto the caller's NavigationStack; a nested one here
        // stacked two bars and made the top inset jump.
        Group {
            ZStack {
                CosmicBackgroundView(element: nil)
                    .ignoresSafeArea()
                
                ScrollView {
                    VStack(spacing: 16) {
                        PremiumScreenHeader(
                            eyebrow: "hero.moonEvents.eyebrow".localized,
                            title: "hero.moonEvents.title".localized,
                            subtitle: "hero.moonEvents.body".localized,
                            accent: .accentPrimary,
                            chips: ["hero.moonEvents.chip.0".localized, "hero.moonEvents.chip.1".localized, "hero.moonEvents.chip.2".localized]
                        )

                        if isLoading {
                            ProgressView("Loading moon events...")
                                .tint(.white)
                        } else if events.isEmpty {
                            CardView {
                                VStack(alignment: .leading, spacing: 8) {
                                    Text("ui.moonEvents.0".localized)
                                        .font(.headline)
                                    Text("ui.moonEvents.1".localized)
                                        .font(.caption)
                                        .foregroundStyle(Color.textSecondary)
                                }
                            }
                        } else {
                            PremiumSectionHeader(
                title: "section.moonEvents.0.title".localized,
                subtitle: "section.moonEvents.0.subtitle".localized
            )

                            ForEach(events) { event in
                                CardView {
                                    VStack(alignment: .leading, spacing: 6) {
                                        HStack {
                                            Text(event.type)
                                                .font(.headline)
                                            Spacer()
                                            Text(Self.friendlyDate(event.date))
                                                .font(.caption)
                                                .foregroundStyle(Color.textSecondary)
                                        }
                                        // The server often sends the same words as type and phase.
                                        if event.phase.caseInsensitiveCompare(event.type) != .orderedSame {
                                            Text(event.phase)
                                                .font(.subheadline)
                                        }
                                        Text(event.description)
                                            .font(.caption)
                                            .foregroundStyle(Color.textSecondary)
                                    }
                                }
                            }
                        }
                    }
                    .padding()
                    .readableContainer()
                }
            }
            .navigationTitle("screen.moonEvents".localized)
            .navigationBarTitleDisplayMode(.inline)
            .task {
                await load()
            }
        }
    }
    
    @MainActor
    private func load() async {
        isLoading = true
        defer { isLoading = false }
        do {
            let response: V2ApiResponse<UpcomingMoonEventsResponse> = try await APIClient.shared.fetch(.upcomingMoonEvents)
            events = response.data.events
        } catch {
            self.error = error.localizedDescription
        }
    }
}

#Preview {
    MoonEventsView()
        .preferredColorScheme(.dark)
}
