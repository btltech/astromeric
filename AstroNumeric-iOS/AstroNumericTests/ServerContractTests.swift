import XCTest
@testable import AstroNumeric

/// Decodes real server responses with the app's own models and decoder.
///
/// The files come from `backend/scripts/dump_contract_fixtures.py`, which calls
/// every route the app uses for three made-up people (birth time known, birth
/// time unknown, born inside the Arctic Circle). A field the server renames or
/// drops still answers 200, and the screen that needed it shows an error on the
/// device; here it fails a test instead. Re-run the script after any server
/// change to a response the app reads.
final class ServerContractTests: XCTestCase {
    private static let fixtures = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent()  // AstroNumericTests
        .deletingLastPathComponent()  // AstroNumeric-iOS
        .deletingLastPathComponent()  // repository root
        .appendingPathComponent("contract-fixtures/server")

    private static let people = ["full", "no_time", "polar"]

    /// The same decoder the app's APIClient uses.
    private static let decoder: JSONDecoder = {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601WithOptionalFractionalSeconds
        return decoder
    }()

    private func data(_ folder: String, _ name: String) throws -> Data {
        let url = Self.fixtures.appendingPathComponent("\(folder)/\(name).json")
        return try Data(contentsOf: url)
    }

    @discardableResult
    private func decode<T: Decodable>(
        _ type: T.Type, _ folder: String, _ name: String,
        file: StaticString = #filePath, line: UInt = #line
    ) -> T? {
        do {
            return try Self.decoder.decode(V2ApiResponse<T>.self, from: data(folder, name)).data
        } catch {
            XCTFail("\(folder)/\(name) does not decode as \(T.self): \(error)", file: file, line: line)
            return nil
        }
    }

    func testFixturesArePresent() throws {
        for folder in Self.people + ["shared"] {
            let url = Self.fixtures.appendingPathComponent(folder)
            let files = try FileManager.default.contentsOfDirectory(atPath: url.path)
            XCTAssertFalse(files.isEmpty, "no fixtures in \(url.path)")
        }
    }

    func testChartScreensDecode() {
        for person in Self.people {
            decode(ChartData.self, person, "charts_natal")
            decode(ProgressedChartResponse.self, person, "charts_progressed")
            decode(AdvancedChartResponse.self, person, "charts_solar_arc")
            decode(AdvancedChartResponse.self, person, "charts_lunar_return")
            decode(AdvancedChartResponse.self, person, "charts_relocation")
            decode(ProfectionsResponse.self, person, "charts_profections")
            decode(DeclinationsResponse.self, person, "charts_declinations")
            decode(CompositeChartResponse.self, person, "charts_composite")
        }
        decode([FixedStarConjunction].self, "shared", "fixed_stars")
    }

    /// The Synastry screen failed to open on device: the server sent
    /// `transit_planet`/`natal_point` where the app reads `planet1`/`planet2`.
    func testSynastryScreenDecodesAndListsContacts() {
        for person in Self.people {
            guard let synastry = decode(SynastryChartResponse.self, person, "charts_synastry") else { continue }
            XCTAssertFalse(synastry.synastryAspects.isEmpty, "\(person): no contacts listed")
        }
    }

    func testRelationshipScreensDecode() {
        for person in Self.people {
            decode(CompatibilityResult.self, person, "compat_romantic")
            decode(CompatibilityResult.self, person, "compat_friendship")
        }
        decode(FriendProfile.self, "shared", "friends_add")
        decode([FriendProfile].self, "shared", "friends_list")
        decode([FriendCompatibility].self, "shared", "friends_compare_all")
    }

    func testDailyScreensDecode() {
        for person in Self.people {
            decode(DailyFeaturesData.self, person, "daily_reading")
            decode(MorningBriefData.self, person, "daily_brief")
            decode(DoDontData.self, person, "daily_do_dont")
            decode(AffirmationResponse.self, person, "daily_affirmation")
            decode(WeeklyForecastResponse.self, person, "daily_forecast")
            decode(PredictionData.self, person, "forecast_daily")
            decode(PredictionData.self, person, "forecast_weekly")
            decode(PredictionData.self, person, "forecast_monthly")
        }
        decode(TarotCard.self, "shared", "daily_tarot")
    }

    func testMoonAndTimingScreensDecode() {
        for person in Self.people {
            decode(MoonRitualResponse.self, person, "moon_ritual")
            decode(TimingAdvicePayload.self, person, "timing_advice")
            decode(TimingAdvicePayload.self, person, "timing_advice_located")
        }
        decode(MoonData.self, "shared", "moon_phase")
        decode(MoonPhaseData.self, "shared", "moon_phase")
        decode(UpcomingMoonEventsResponse.self, "shared", "moon_upcoming")
    }

    func testNumerologyAndYearScreensDecode() {
        for person in Self.people {
            decode(NumerologyData.self, person, "numerology_profile")
            decode(YearAheadForecast.self, person, "year_ahead")
            decode(LifePhaseData.self, person, "life_phase")
        }
    }

    func testHabitsJournalAndLearningDecode() throws {
        decode(HabitResponse.self, "shared", "habits_create")
        decode(HabitEntry.self, "shared", "habits_log_entry")
        decode([HabitResponse].self, "shared", "habits_list")
        decode(HabitDeleteResult.self, "shared", "habits_delete")
        // The journal's prompts silently never loaded: the server sends
        // objects with a `text` field, the app expected plain strings.
        let prompts = decode(JournalPromptsResponse.self, "shared", "journal_prompts")
        XCTAssertFalse(prompts?.prompts.isEmpty ?? true)
        XCTAssertFalse(prompts?.prompts.first?.isEmpty ?? true)
        // The glossary comes back without the usual envelope.
        XCTAssertNoThrow(
            try Self.decoder.decode(PaginatedGlossaryEntries.self, from: data("shared", "learning_glossary"))
        )
    }
}
