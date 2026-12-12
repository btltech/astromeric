// HabitsVM.swift
// ViewModel for lunar-aligned habit tracking

import SwiftUI
import Observation

@Observable
final class HabitsVM {
    // MARK: - State
    
    var habits: [LocalHabit] = []
    var categories: [LocalHabitCategory] = []
    var lunarGuidance: LunarHabitGuidance?
    var currentMoonPhase: String = "waxing_crescent"
    var selectedCategory: String = "all"
    var isLoading = false
    var error: String?
    /// The habit just added, so the screen can bring it into view; it lands
    /// below the lunar card, stats and filters, well off-screen.
    var lastCreatedHabitID: String?
    /// Ids the server returned on the last successful load. Only these are synced;
    /// the rest live on this device only (made offline, or left over from the old
    /// shared server list, which no longer exists).
    private var serverHabitIDs: Set<String> = []
    
    // MARK: - Computed Properties
    
    var filteredHabits: [LocalHabit] {
        if selectedCategory == "all" {
            return habits
        }
        return habits.filter { $0.category == selectedCategory }
    }
    
    var todayCompletedCount: Int {
        habits.filter { $0.isCompletedToday }.count
    }
    
    var overallStreak: Int {
        habits.map { $0.currentStreak }.max() ?? 0
    }

    var suggestedNextHabit: LocalHabit? {
        // Prefer an incomplete habit aligned with today's lunar guidance.
        let incomplete = habits.filter { !$0.isCompletedToday }
        guard !incomplete.isEmpty else { return nil }

        if let guidance = lunarGuidance {
            if let aligned = incomplete.first(where: { guidance.idealHabits.contains($0.category) }) {
                return aligned
            }
        }
        return incomplete.first
    }

    func totalCount(for categoryId: String) -> Int {
        if categoryId == "all" {
            return habits.count
        }
        return habits.filter { $0.category == categoryId }.count
    }

    func completedCount(for categoryId: String) -> Int {
        if categoryId == "all" {
            return habits.filter { $0.isCompletedToday }.count
        }
        return habits.filter { $0.category == categoryId && $0.isCompletedToday }.count
    }
    
    // MARK: - Dependencies
    
    private let repository: HabitRepository

    init(repository: HabitRepository = DefaultHabitRepository()) {
        self.repository = repository
    }
    
    // MARK: - Actions
    
    @MainActor
    func loadData() async {
        guard !isLoading else { return }
        isLoading = true
        error = nil
        defer { isLoading = false }
        
        // Load in parallel
        await withTaskGroup(of: Void.self) { group in
            group.addTask { await self.fetchCategories() }
            group.addTask { await self.fetchLunarGuidance() }
            group.addTask { await self.fetchHabits() }
        }
    }
    
    @MainActor
    private func fetchCategories() async {
        // Backend doesn't have categories endpoint - use local fallbacks
        categories = LocalHabitCategory.fallbackCategories
    }
    
    @MainActor
    private func fetchLunarGuidance() async {
        // There's no lunar-guidance endpoint. This used to show the Waxing
        // Crescent guide every day; take the phase from the same live moon the
        // other screens use and pick its guide.
        let moon: V2ApiResponse<MoonData>? = try? await APIClient.shared.fetch(
            .currentMoon,
            cachePolicy: .cacheFirst
        )
        let phase = moon?.data.phaseName.flatMap(MoonPhase.from(apiString:))
        lunarGuidance = phase.map(LunarHabitGuidance.forPhase) ?? .fallback
        currentMoonPhase = lunarGuidance?.phase ?? "waxing_crescent"
    }
    
    @MainActor
    private func fetchHabits() async {
        do {
            let remoteHabits = try await repository.fetchHabits(cachePolicy: .networkFirst)
            let local = await repository.loadLocalHabits() ?? []
            serverHabitIDs = Set(remoteHabits.map(\.id))
            habits = Self.merged(remote: remoteHabits.map(LocalHabit.init(api:)), local: local)
            await repository.saveLocalHabits(habits)
        } catch {
            // Backend not available/deployed yet: fall back to locally saved habits.
            if let cached = await repository.loadLocalHabits() {
                habits = cached
            } else if habits.isEmpty {
                habits = []
            }
        }
    }
    
    @MainActor
    func createHabit(name: String, category: String, description: String = "") async -> Bool {
        isLoading = true
        error = nil
        defer { isLoading = false }
        
        do {
            let request = CreateHabitRequest(name: name, category: category, frequency: "daily", description: description)
            let response = try await repository.createHabit(request)
            
            // Convert response to local habit model
            let newHabit = LocalHabit(api: response)
            serverHabitIDs.insert(newHabit.id)
            habits.insert(newHabit, at: 0)
            revealNewHabit(newHabit)
            await repository.saveLocalHabits(habits)
            HapticManager.notification(.success)
            return true
        } catch {
            // Local fallback so the feature remains usable without backend.
            let newHabit = LocalHabit(
                id: UUID().uuidString,
                name: name,
                category: category,
                emoji: categoryEmoji(for: category),
                currentStreak: 0,
                longestStreak: 0,
                completionRate: 0,
                isCompletedToday: false,
                lastCompleted: nil
            )
            habits.insert(newHabit, at: 0)
            revealNewHabit(newHabit)
            await repository.saveLocalHabits(habits)
            self.error = "Saved on this device only. It will not sync to your account until the connection is back."
            HapticManager.notification(.warning)
            return true
        }
    }
    
    /// A filter for another category would hide the habit just made, so widen
    /// it before pointing the screen at the new row.
    @MainActor
    private func revealNewHabit(_ habit: LocalHabit) {
        if selectedCategory != "all" && selectedCategory != habit.category {
            selectedCategory = "all"
        }
        lastCreatedHabitID = habit.id
    }

    @MainActor
    func toggleHabitCompletion(_ habit: LocalHabit) async {
        guard let index = habits.firstIndex(where: { $0.id == habit.id }) else { return }
        
        let previous = habits[index]
        let wasCompleted = habits[index].isCompletedToday
        
        // Optimistic update
        withAnimation(.spring(duration: 0.3)) {
            habits[index].isCompletedToday.toggle()
            if !wasCompleted {
                habits[index].currentStreak += 1
                habits[index].lastCompleted = Date()
            } else {
                habits[index].currentStreak = max(0, habits[index].currentStreak - 1)
            }
        }
        
        HapticManager.impact(.medium)
        await repository.saveLocalHabits(habits)
        
        // Sync with backend: only habits the server knows. Device-only habits stay
        // ticked here instead of failing and flipping back.
        guard serverHabitIDs.contains(habit.id), let habitIdInt = Int(habit.id) else { return }
        do {
            _ = try await repository.logHabitEntry(habitId: habitIdInt, completed: !wasCompleted, note: nil)
        } catch {
            // Revert on failure
            withAnimation {
                habits[index] = previous
            }
            await repository.saveLocalHabits(habits)
        }
    }
    
    @MainActor
    func deleteHabit(_ habit: LocalHabit) {
        withAnimation {
            habits.removeAll { $0.id == habit.id }
        }
        let onServer = serverHabitIDs.remove(habit.id) != nil
        Task {
            await repository.saveLocalHabits(habits)
            // Otherwise the next load would bring it back from the server.
            if onServer { try? await repository.deleteHabit(id: habit.id) }
        }
        HapticManager.notification(.warning)
    }

    /// Server habits first (they carry the real streaks), then habits that exist
    /// only on this device, so a load never wipes what the person made offline.
    static func merged(remote: [LocalHabit], local: [LocalHabit]) -> [LocalHabit] {
        let remoteIDs = Set(remote.map(\.id))
        return remote + local.filter { !remoteIDs.contains($0.id) }
    }
    
    // MARK: - Helpers
    
    private func categoryEmoji(for category: String) -> String {
        LocalHabit.emoji(for: category)
    }

    func isPhaseGoodFor(category: String) -> Bool {
        guard let guidance = lunarGuidance else { return true }
        return guidance.idealHabits.contains(category)
    }
}

extension LocalHabit {
    init(api: HabitResponse) {
        let last = api.summary.lastCompleted.flatMap(LocalHabit.parseISO8601)
        self.init(
            id: api.id,
            name: api.name,
            category: api.category,
            emoji: LocalHabit.emoji(for: api.category),
            currentStreak: api.summary.currentStreak,
            longestStreak: api.summary.longestStreak,
            completionRate: api.summary.completionRate,
            isCompletedToday: last.map { Calendar.current.isDateInToday($0) } ?? false,
            lastCompleted: last
        )
    }

    /// Accepts times with or without fractional seconds.
    static func parseISO8601(_ value: String) -> Date? {
        let plain = ISO8601DateFormatter()
        if let date = plain.date(from: value) { return date }
        let fractional = ISO8601DateFormatter()
        fractional.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return fractional.date(from: value)
    }

    static func emoji(for category: String) -> String {
        let emojis: [String: String] = [
            "exercise": "🏃",
            "meditation": "🧘",
            "learning": "📚",
            "creative": "🎨",
            "social": "👥",
            "productivity": "💼",
            "health": "🥗",
            "rest": "😴",
            "financial": "💰",
            "spiritual": "✨"
        ]
        return emojis[category] ?? "✅"
    }
}

// MARK: - Local Models (for UI state, distinct from API models)

struct LocalHabit: Identifiable, Codable, Equatable {
    var id: String
    var name: String
    var category: String
    var emoji: String
    var currentStreak: Int
    var longestStreak: Int
    var completionRate: Double
    var isCompletedToday: Bool
    var lastCompleted: Date?
    
}

struct LocalHabitCategory: Identifiable, Codable {
    let id: String
    let name: String
    let emoji: String
    let description: String
    let bestPhases: [String]
    let avoidPhases: [String]
    
    enum CodingKeys: String, CodingKey {
        case id, name, emoji, description
        case bestPhases = "best_phases"
        case avoidPhases = "avoid_phases"
    }
    
    static let fallbackCategories: [LocalHabitCategory] = [
        LocalHabitCategory(id: "exercise", name: "Exercise", emoji: "🏃", description: "Physical activity", bestPhases: ["first_quarter", "full_moon"], avoidPhases: ["waning_crescent"]),
        LocalHabitCategory(id: "meditation", name: "Meditation", emoji: "🧘", description: "Mindfulness", bestPhases: ["new_moon", "waning_crescent"], avoidPhases: []),
        LocalHabitCategory(id: "learning", name: "Learning", emoji: "📚", description: "Study & skills", bestPhases: ["waxing_crescent", "first_quarter"], avoidPhases: []),
        LocalHabitCategory(id: "creative", name: "Creative", emoji: "🎨", description: "Art & creation", bestPhases: ["waxing_gibbous", "full_moon"], avoidPhases: []),
        LocalHabitCategory(id: "health", name: "Health", emoji: "🥗", description: "Diet & self-care", bestPhases: ["new_moon", "waxing_crescent"], avoidPhases: []),
        LocalHabitCategory(id: "spiritual", name: "Spiritual", emoji: "✨", description: "Practice & ritual", bestPhases: ["new_moon", "full_moon"], avoidPhases: [])
    ]
}

protocol HabitRepository {
    func fetchHabits(cachePolicy: CachePolicy) async throws -> [HabitResponse]
    func createHabit(_ request: CreateHabitRequest) async throws -> HabitResponse
    func logHabitEntry(habitId: Int, completed: Bool, note: String?) async throws -> HabitEntry
    func deleteHabit(id: String) async throws
    func loadLocalHabits() async -> [LocalHabit]?
    func saveLocalHabits(_ habits: [LocalHabit]) async
}

struct DefaultHabitRepository: HabitRepository {
    private let api: APIService
    private let localDomain = "habits"
    private let localKey = "local_habits.v1"
    private let legacyKey = "astromeric.local_habits.v1"

    private let ownerId: () -> String?

    init(api: APIService = LiveAPIService(), ownerId: @escaping () -> String? = { FriendsOwnerKey.habitsOwnerId() }) {
        self.api = api
        self.ownerId = ownerId
    }

    /// The server keeps one habit list per install, keyed by a Keychain secret.
    /// Without one there is nothing to sync, and the device copy is used.
    private func requireOwner() throws -> String {
        guard let owner = ownerId() else { throw URLError(.userAuthenticationRequired) }
        return owner
    }

    func fetchHabits(cachePolicy: CachePolicy = .networkFirst) async throws -> [HabitResponse] {
        let owner = try requireOwner()
        let response: V2ApiResponse<[HabitResponse]> = try await api.fetch(
            .habitsList(ownerId: owner),
            cachePolicy: cachePolicy
        )
        return response.data
    }

    func createHabit(_ request: CreateHabitRequest) async throws -> HabitResponse {
        let owner = try requireOwner()
        let response: V2ApiResponse<HabitResponse> = try await api.fetch(
            .createHabit(request, ownerId: owner),
            cachePolicy: .networkFirst
        )
        return response.data
    }

    func logHabitEntry(habitId: Int, completed: Bool, note: String? = nil) async throws -> HabitEntry {
        let owner = try requireOwner()
        let response: V2ApiResponse<HabitEntry> = try await api.fetch(
            .logHabitEntry(habitId: habitId, completed: completed, note: note, ownerId: owner),
            cachePolicy: .networkFirst
        )
        return response.data
    }

    func deleteHabit(id: String) async throws {
        let owner = try requireOwner()
        let _: V2ApiResponse<HabitDeleteResult> = try await api.fetch(
            .deleteHabit(id: id, ownerId: owner),
            cachePolicy: .networkFirst
        )
    }

    func loadLocalHabits() async -> [LocalHabit]? {
        if let habits = await LocalDomainDatabase.shared.load([LocalHabit].self, domain: localDomain, key: localKey) {
            return habits
        }
        guard let data = UserDefaults.standard.data(forKey: legacyKey),
              let habits = try? JSONDecoder().decode([LocalHabit].self, from: data) else {
            return nil
        }
        await saveLocalHabits(habits)
        UserDefaults.standard.removeObject(forKey: legacyKey)
        return habits
    }

    func saveLocalHabits(_ habits: [LocalHabit]) async {
        if habits.isEmpty {
            await LocalDomainDatabase.shared.remove(domain: localDomain, key: localKey)
        } else {
            await LocalDomainDatabase.shared.save(habits, domain: localDomain, key: localKey)
        }
    }
}

struct LunarHabitGuidance: Codable {
    let phase: String
    let phaseName: String
    let emoji: String
    let theme: String
    let bestFor: [String]
    let avoid: [String]
    let energy: String
    let idealHabits: [String]
    let powerScoreModifier: Double
    
    enum CodingKeys: String, CodingKey {
        case phase, emoji, theme, energy
        case phaseName = "phase_name"
        case bestFor = "best_for"
        case avoid
        case idealHabits = "ideal_habits"
        case powerScoreModifier = "power_score_modifier"
    }
    
    /// Habit guidance for each lunar phase.
    static func forPhase(_ phase: MoonPhase) -> LunarHabitGuidance {
        switch phase {
        case .newMoon:
            return LunarHabitGuidance(phase: "new_moon", phaseName: "New Moon", emoji: "🌑", theme: "Fresh Starts",
                bestFor: ["Setting intentions", "Starting a new habit", "Planning the month"],
                avoid: ["Big launches", "Overcommitting"], energy: "Quiet, receptive",
                idealHabits: ["meditation", "learning", "spiritual"], powerScoreModifier: 1.0)
        case .waxingCrescent:
            return .fallback
        case .firstQuarter:
            return LunarHabitGuidance(phase: "first_quarter", phaseName: "First Quarter", emoji: "🌓", theme: "Push Through",
                bestFor: ["Sticking with a new routine", "Solving obstacles", "Committing to a plan"],
                avoid: ["Indecision", "Skipping days"], energy: "Active, testing",
                idealHabits: ["exercise", "learning", "health"], powerScoreModifier: 1.15)
        case .waxingGibbous:
            return LunarHabitGuidance(phase: "waxing_gibbous", phaseName: "Waxing Gibbous", emoji: "🌔", theme: "Refine and Build",
                bestFor: ["Fine-tuning habits", "Consistency", "Preparing for results"],
                avoid: ["Rushing", "Perfectionism"], energy: "Building, focused",
                idealHabits: ["exercise", "health", "creative"], powerScoreModifier: 1.1)
        case .fullMoon:
            return LunarHabitGuidance(phase: "full_moon", phaseName: "Full Moon", emoji: "🌕", theme: "Peak and Celebrate",
                bestFor: ["Reviewing progress", "Celebrating streaks", "Social habits"],
                avoid: ["Starting something new", "Overexertion"], energy: "High, emotional",
                idealHabits: ["creative", "spiritual", "meditation"], powerScoreModifier: 1.2)
        case .waningGibbous:
            return LunarHabitGuidance(phase: "waning_gibbous", phaseName: "Waning Gibbous", emoji: "🌖", theme: "Share and Adjust",
                bestFor: ["Teaching what worked", "Adjusting routines", "Gratitude practice"],
                avoid: ["Holding on to what isn't working"], energy: "Settling, generous",
                idealHabits: ["meditation", "learning", "spiritual"], powerScoreModifier: 1.0)
        case .lastQuarter:
            return LunarHabitGuidance(phase: "last_quarter", phaseName: "Last Quarter", emoji: "🌗", theme: "Release",
                bestFor: ["Dropping a habit", "Decluttering", "Honest review"],
                avoid: ["Clinging to old patterns"], energy: "Clearing, reflective",
                idealHabits: ["meditation", "health", "learning"], powerScoreModifier: 0.95)
        case .waningCrescent:
            return LunarHabitGuidance(phase: "waning_crescent", phaseName: "Waning Crescent", emoji: "🌘", theme: "Rest and Reset",
                bestFor: ["Sleep and recovery", "Gentle routines", "Reflection"],
                avoid: ["Overexertion", "Forcing new starts"], energy: "Low, restorative",
                idealHabits: ["meditation", "health"], powerScoreModifier: 0.9)
        }
    }

    static let fallback = LunarHabitGuidance(
        phase: "waxing_crescent",
        phaseName: "Waxing Crescent",
        emoji: "🌒",
        theme: "Building Momentum",
        bestFor: ["Taking first steps", "Building routines", "Learning new skills"],
        avoid: ["Giving up early", "Overanalyzing"],
        energy: "Increasing, hopeful",
        idealHabits: ["exercise", "learning", "creative", "health"],
        powerScoreModifier: 1.1
    )
}

struct HabitDeleteResult: Codable {
    let deleted: Bool
}

struct HabitResponse: Codable {
    let id: String
    let name: String
    let description: String
    let category: String
    let createdDate: String
    let entries: [HabitEntry]
    let summary: HabitSummary
    
    enum CodingKeys: String, CodingKey {
        case id, name, description, category, entries, summary
        case createdDate = "created_date"
    }
}

struct HabitSummary: Codable {
    let habitId: String
    let habitName: String
    let totalDays: Int
    let completedDays: Int
    let currentStreak: Int
    let longestStreak: Int
    let completionRate: Double
    let lastCompleted: String?

    enum CodingKeys: String, CodingKey {
        case habitId = "habit_id"
        case habitName = "habit_name"
        case totalDays = "total_days"
        case completedDays = "completed_days"
        case currentStreak = "current_streak"
        case longestStreak = "longest_streak"
        case completionRate = "completion_rate"
        case lastCompleted = "last_completed"
    }
}

struct HabitEntry: Codable {
    let id: String
    let habitName: String
    let category: String
    let date: String
    let completed: Bool
    let notes: String?
    let streakDays: Int
    
    enum CodingKeys: String, CodingKey {
        case id, category, date, completed, notes
        case habitName = "habit_name"
        case streakDays = "streak_days"
    }
}
