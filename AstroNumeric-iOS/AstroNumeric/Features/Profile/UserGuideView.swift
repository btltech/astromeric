// UserGuideView.swift
// Comprehensive in-app user guide for AstroNumeric

import SwiftUI

struct UserGuideView: View {
    @State private var expandedSection: String? = nil

    var body: some View {
        ZStack {
            CosmicBackgroundView(element: nil).ignoresSafeArea()
            ScrollView {
                VStack(spacing: 16) {
                    PremiumScreenHeader(
                        eyebrow: "hero.userGuide.eyebrow".localized,
                        title: "hero.userGuide.title".localized,
                        subtitle: "hero.userGuide.body".localized,
                        accent: .accentPrimary,
                        chips: ["hero.userGuide.chip.0".localized, "hero.userGuide.chip.1".localized, "hero.userGuide.chip.2".localized]
                    )

                    PremiumSectionHeader(
                title: "section.userGuide.0.title".localized,
                subtitle: "section.userGuide.0.subtitle".localized
            )

                    ForEach(guide, id: \.title) { section in
                        GuideSection(
                            section: section,
                            isExpanded: expandedSection == section.title,
                            onTap: {
                                withAnimation(.spring(response: 0.35)) {
                                    expandedSection = expandedSection == section.title ? nil : section.title
                                }
                                HapticManager.impact(.light)
                            }
                        )
                    }
                    Spacer(minLength: 32)
                }
                .padding()
                .readableContainer()
            }
        }
        .navigationTitle("screen.userGuide".localized)
        .navigationBarTitleDisplayMode(.inline)
    }

    // MARK: - Guide Data

    private let guide: [GuideSectionData] = [
        GuideSectionData(
            title: "Getting Started",
            icon: "star.circle.fill",
            iconColor: .purple,
            items: [
                GuideItem(heading: "Create your profile",
                          body: "Go to Profile → Create Profile. Enter your name, birth date, birth time if you know it, and birthplace. Pick the birthplace from the suggestions so the right time zone is used."),
                GuideItem(heading: "Why birth time matters",
                          body: "Birth time sets your Rising sign and the twelve houses, and can change your Moon sign on days the Moon changes sign. Without it the app uses noon, and marks the Rising sign and houses as estimated. Everything else, such as your Sun sign, planets in signs and numerology, stays accurate."),
                GuideItem(heading: "Data quality",
                          body: "Each profile shows how complete its birth data is: Full Data (date, exact time and place), No Birth Time (date and place) or Date Only. Readings and charts tell you when a result depends on data you have not added."),
                GuideItem(heading: "Several profiles",
                          body: "Add profiles for yourself, a partner, family or friends. Tap a profile in the Profile screen to make it active. Touch and hold a profile to edit or delete it."),
            ]
        ),
        GuideSectionData(
            title: "Home & Readings",
            icon: "sun.max.fill",
            iconColor: .orange,
            items: [
                GuideItem(heading: "Your daily reading",
                          body: "Home shows today's headline, your Personal Day and the Moon. Open the reading for the full version: an overview, an overall energy score out of 10, what to embrace and avoid, today's strongest transits and a section for each area of life."),
                GuideItem(heading: "Weekly and monthly readings",
                          body: "Switch between Daily, Weekly and Monthly at the top of the reading. Each looks at its own period, so the scores can differ from today's."),
                GuideItem(heading: "Weekly Pulse",
                          body: "A score for each of the next seven days, as a percentage, so you can see which days run easier and which ask for more care."),
                GuideItem(heading: "Time Travel",
                          body: "Drag the slider on Home to preview up to seven days back or ahead. Let go at Today to return to the present."),
                GuideItem(heading: "Personal Day Number",
                          body: "Your birth month and day plus today's date, reduced to one digit. It sets the numerology tone for the day: a 1 day favours new starts, a 6 day favours care and responsibility, and so on."),
                GuideItem(heading: "How scores work",
                          body: "Daily, weekly and monthly readings score out of 10. Compatibility, Weekly Pulse and timing scores are percentages. About 5 out of 10 is an ordinary day; the score shows how much the sky helps or pushes back, not whether the day will be good or bad."),
            ]
        ),
        GuideSectionData(
            title: "Numerology",
            icon: "number.circle.fill",
            iconColor: .indigo,
            items: [
                GuideItem(heading: "Life Path Number",
                          body: "Your most important number, from your full birth date. It describes your core purpose and the broad themes you meet through life."),
                GuideItem(heading: "Expression Number",
                          body: "From all the letters of your full birth name. It describes your natural talents and how you express yourself."),
                GuideItem(heading: "Soul Urge Number",
                          body: "From the vowels in your name. It describes what you want deep down, even when you can't put it into words."),
                GuideItem(heading: "Personality Number",
                          body: "From the consonants in your name. It describes the side of you others see first."),
                GuideItem(heading: "Personal Year & Month",
                          body: "Your Personal Year is your birth month and day plus the current year, reduced to one digit. It runs through a nine-year cycle. Your Personal Month adds the calendar month on top."),
                GuideItem(heading: "Pythagorean or Chaldean",
                          body: "Pythagorean (1 to 9) is the modern Western system. Chaldean (1 to 8) is an older system that treats 9 as sacred. Use the switch at the top of the Numerology screen; the two systems give different name numbers."),
            ]
        ),
        GuideSectionData(
            title: "Birth Chart",
            icon: "moon.stars.fill",
            iconColor: .blue,
            items: [
                GuideItem(heading: "Reading your chart",
                          body: "Charts → Birth Chart shows your Big Three (Sun, Moon, Rising), each planet's sign and house, the aspects between planets and the house cusps. Start with the Big Three, then move to the details."),
                GuideItem(heading: "Planets",
                          body: "Sun = identity, Moon = emotions, Mercury = communication, Venus = love and values, Mars = drive, Jupiter = growth, Saturn = discipline, Uranus = change, Neptune = dreams, Pluto = transformation. ℞ next to a planet means it was retrograde when you were born."),
                GuideItem(heading: "Signs",
                          body: "The sign a planet is in colours how it acts. Mars in Aries is direct; Mars in Libra is diplomatic."),
                GuideItem(heading: "Houses",
                          body: "The 12 houses are areas of life. 1 self, 2 money, 3 communication, 4 home, 5 creativity, 6 health and work, 7 partners, 8 shared resources and change, 9 beliefs and travel, 10 career, 11 friends and groups, 12 rest and the hidden. The app uses Placidus houses."),
                GuideItem(heading: "Aspects",
                          body: "Aspects are angles between planets. Conjunction (0°) blends, sextile (60°) opens doors, square (90°) creates tension, trine (120°) flows easily, opposition (180°) asks for balance. The orb is how far from exact an aspect is; smaller is stronger."),
                GuideItem(heading: "Estimated parts",
                          body: "With no birth time, the Rising sign, houses and anything that depends on them are marked estimated. If the Moon changed sign on your birthday, the Moon sign is marked too. Add your birth time in Profile to make them exact."),
            ]
        ),
        GuideSectionData(
            title: "Advanced Charts",
            icon: "circle.hexagongrid.fill",
            iconColor: .cyan,
            items: [
                GuideItem(heading: "Progressions & Solar Arc",
                          body: "Two ways to move your birth chart forward in time. Progressions take one day after birth for each year of life; Solar Arc moves every planet by the same amount as the progressed Sun. Both show slow inner growth."),
                GuideItem(heading: "Synastry & Composite",
                          body: "Synastry lays one chart over another to show how two people affect each other. Composite blends both charts into one chart for the relationship itself."),
                GuideItem(heading: "Lunar Return",
                          body: "The chart for the moment the Moon comes back to its birth position, about every 27 days. Use it for the emotional tone of the coming month."),
                GuideItem(heading: "Profections",
                          body: "Each birthday moves your focus to the next house, one per year. The planet that rules that house is your Time Lord for the year."),
                GuideItem(heading: "Relocation",
                          body: "Your birth chart recast for another city. The planets keep their signs, but the Rising sign and houses move."),
                GuideItem(heading: "Declinations & Fixed Stars",
                          body: "Declinations show planets north or south of the celestial equator, including parallels and out-of-bounds planets. Fixed Stars lists bright stars within a degree of your planets."),
            ]
        ),
        GuideSectionData(
            title: "Compatibility",
            icon: "heart.fill",
            iconColor: .pink,
            items: [
                GuideItem(heading: "How it works",
                          body: "Compatibility compares two charts: the aspects between your planets, how your elements mix and how your Life Path numbers relate. You get an overall score, a score for each area, and the strengths and challenges behind them."),
                GuideItem(heading: "Cosmic Circle",
                          body: "Add friends and family in Relationships. Mark each as friendship, romantic or professional. Friends you add are saved to your account; saved comparisons stay on this phone."),
                GuideItem(heading: "What the score means",
                          body: "Most pairs score in the 60s and 70s. Higher means more natural ease; lower means more friction to work with. Read the strengths and challenges, not just the number. No score predicts how a relationship will go; your choices do."),
            ]
        ),
        GuideSectionData(
            title: "Timing & the Moon",
            icon: "clock.fill",
            iconColor: .green,
            items: [
                GuideItem(heading: "Timing Advisor",
                          body: "Pick an activity, such as a meeting, a date or signing a contract. You get today's score for it, the best and worst windows over the next few days and a better day if one stands out. It weighs the planetary hour, the Moon and your own transits."),
                GuideItem(heading: "Planetary hours",
                          body: "An old system that gives each hour a ruling planet. Day hours run from sunrise to sunset and night hours from sunset to sunrise, so their length changes with the seasons. The app uses real sunrise and sunset for your place."),
                GuideItem(heading: "Moon Phase & Moon Events",
                          body: "Moon Phase shows today's phase and sign. Moon Events lists the coming New, Full and quarter Moons with exact times."),
                GuideItem(heading: "Void-of-course Moon",
                          body: "The stretch between the Moon's last major aspect in a sign and its move into the next sign. It is traditionally a time to finish things rather than start them."),
                GuideItem(heading: "Retrogrades",
                          body: "A planet looks like it moves backwards from Earth. Daily Guide shows which planets are retrograde. Treat these periods as a time to review, repair and revisit."),
                GuideItem(heading: "Temporal Matrix",
                          body: "One screen with your current life phase, numerology cycles and timing signals side by side."),
            ]
        ),
        GuideSectionData(
            title: "Year Ahead",
            icon: "calendar.circle.fill",
            iconColor: .teal,
            items: [
                GuideItem(heading: "Solar Return",
                          body: "The moment the Sun comes back to where it was when you were born, close to your birthday. It starts your personal year. With a birth time the app gives the exact moment; without one it shows the window it falls in."),
                GuideItem(heading: "Life Phase",
                          body: "Places you in a chapter of life set by slow cycles, such as the Saturn Return around 29, the midlife crossing in the early 40s and the Chiron Return around 50, with what that phase asks of you."),
                GuideItem(heading: "Eclipses",
                          body: "Eclipses are strong New and Full Moons. The app lists the year's eclipses and flags any that land close to one of your planets or angles."),
                GuideItem(heading: "Month by month",
                          body: "Each month shows your Personal Month number, the main transits and its themes. Slow planets changing sign are listed too."),
            ]
        ),
        GuideSectionData(
            title: "Tools",
            icon: "wand.and.stars",
            iconColor: .mint,
            items: [
                GuideItem(heading: "Calculated or interpretive",
                          body: "Tools marked Calculated come straight from astrology or numerology maths. Interpretive tools, such as Tarot and Affirmation, are prompts for reflection rather than chart calculations."),
                GuideItem(heading: "Oracle",
                          body: "Ask a yes/no question. The answer comes from the Moon, the current planetary hour and live transits."),
                GuideItem(heading: "Tarot",
                          body: "Pull a single card or a three-card spread to reflect on."),
                GuideItem(heading: "Daily Guide",
                          body: "Your Personal Day, the Moon phase, any retrogrades and simple cues for the day."),
                GuideItem(heading: "Habits",
                          body: "Track daily habits. Some days in your personal cycle suit starting a habit and others suit dropping one."),
                GuideItem(heading: "Journal",
                          body: "Write how the day went and compare it with your reading. Entries are kept on this phone."),
                GuideItem(heading: "Birthstone",
                          body: "Stones for your birth month and sign, with their meanings. This is a reference, not a calculation."),
                GuideItem(heading: "Widgets",
                          body: "Home Screen and Lock Screen widgets show your Personal Day, the Moon and your morning brief. Open the app now and then to keep them fresh; iOS decides exactly when they update."),
            ]
        ),
        GuideSectionData(
            title: "Learn",
            icon: "book.fill",
            iconColor: .purple,
            items: [
                GuideItem(heading: "Lessons and tracks",
                          body: "Explore → Learn has short lessons on astrology, the signs, the elements, numerology and timing, grouped into tracks you can follow in order. Each lesson ends with key points, something to try in the app and a quick check."),
                GuideItem(heading: "Glossary",
                          body: "Quick definitions for astrology and numerology words. Open it from Learn."),
                GuideItem(heading: "Progress",
                          body: "Tap Mark as Complete at the end of a lesson. Your progress shows on each track."),
            ]
        ),
        GuideSectionData(
            title: "Notifications",
            icon: "bell.fill",
            iconColor: .yellow,
            items: [
                GuideItem(heading: "Daily reminder",
                          body: "Turn the daily reminder on from Profile, and set exact times on the Notifications screen."),
                GuideItem(heading: "Morning Brief",
                          body: "After the app refreshes your morning brief it schedules a notification for about 7 AM."),
                GuideItem(heading: "Turning alerts off",
                          body: "Switch each kind of alert on or off in the Notifications screen. iOS Settings, Focus and notification permission still decide whether alerts are delivered."),
            ]
        ),
        GuideSectionData(
            title: "Privacy & Settings",
            icon: "lock.shield.fill",
            iconColor: .gray,
            items: [
                GuideItem(heading: "What is sent",
                          body: "Your birth details are sent to our server to calculate readings and charts. Journal entries stay on this phone."),
                GuideItem(heading: "Hide Sensitive Details",
                          body: "Turn this on in Profile to hide names and birth details on screen and in share cards. Readings still use your details to calculate."),
                GuideItem(heading: "Export & import",
                          body: "Use Export in Profile to save a copy of a profile, and Import to bring it back or move it to another phone."),
                GuideItem(heading: "Reading tone",
                          body: "Move the Reading Tone slider in Profile between Practical and Mystical to change how readings are worded."),
                GuideItem(heading: "Pull to refresh",
                          body: "Pull down on a screen to fetch fresh results."),
            ]
        ),
    ]
}

// MARK: - Section Model

struct GuideSectionData {
    let title: String
    let icon: String
    let iconColor: Color
    let items: [GuideItem]
}

struct GuideItem {
    let heading: String
    let body: String
}

// MARK: - Guide Section View

struct GuideSection: View {
    let section: GuideSectionData
    let isExpanded: Bool
    let onTap: () -> Void

    var body: some View {
        CardView {
            VStack(alignment: .leading, spacing: 0) {
                // Header row
                Button(action: onTap) {
                    HStack(spacing: 12) {
                        Image(systemName: section.icon)
                            .font(.title3)
                            .foregroundStyle(section.iconColor)
                            .frame(width: 28)
                            .accessibilityHidden(true)
                        Text(section.title)
                            .font(.headline)
                            .foregroundStyle(Color.primary)
                        Spacer()
                        Image(systemName: isExpanded ? "tern.userGuide.0a".localized : "tern.userGuide.0b".localized)
                            .font(.caption.bold())
                            .foregroundStyle(Color.textSecondary)
                            .accessibilityHidden(true)
                    }
                }
                .buttonStyle(ScaleButtonStyle())
                .accessibilityLabel(section.title)
                .accessibilityHint(isExpanded ? "tern.userGuide.1a".localized : "tern.userGuide.1b".localized)
                .accessibilityAddTraits(.isButton)

                if isExpanded {
                    Divider().padding(.top, 12)
                    VStack(alignment: .leading, spacing: 16) {
                        ForEach(section.items, id: \.heading) { item in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(item.heading)
                                    .font(.subheadline.bold())
                                    .foregroundStyle(section.iconColor)
                                Text(item.body)
                                    .font(.subheadline)
                                    .foregroundStyle(Color.textPrimary)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                        }
                    }
                    .padding(.top, 12)
                    .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
        }
    }
}
