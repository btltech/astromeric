// LessonDetailView.swift
// Detailed lesson content display

import SwiftUI

struct LessonDetailView: View {
    let module: LearningModule
    @State private var hasCompleted = false
    @State private var scrollProgress: CGFloat = 0
    
    private var progressManager: LearningProgressManager { .shared }
    
    var body: some View {
        ZStack {
            CosmicBackgroundView(element: nil)
                .ignoresSafeArea()
            
            ScrollView {
                VStack(alignment: .leading, spacing: 24) {
                    PremiumScreenHeader(
                        eyebrow: module.difficulty.capitalized,
                        title: module.title,
                        subtitle: module.description,
                        accent: .accentPrimary,
                        chips: [module.formattedDuration, module.category.capitalized]
                    )

                    LessonBody(content: module.content)
                        .padding()
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .background(
                            RoundedRectangle(cornerRadius: 16)
                                .fill(.ultraThinMaterial)
                        )
                    
                    if let takeaways = module.takeaways, !takeaways.isEmpty {
                        LessonTakeawaysCard(takeaways: takeaways)
                    }

                    if let quiz = module.quiz, !quiz.isEmpty {
                        LessonQuizCard(questions: quiz)
                            .id(module.id)
                    }

                    // Keywords
                    keywordsSection
                    
                    // Complete button
                    completeButton

                    if let next = nextLesson {
                        NavigationLink {
                            LessonDetailView(module: next)
                        } label: {
                            HStack(spacing: 12) {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text("Up next")
                                        .font(.caption.weight(.semibold))
                                        .foregroundStyle(Color.textSecondary)
                                    Text(next.title)
                                        .font(.headline)
                                        .foregroundStyle(Color.textPrimary)
                                }
                                Spacer()
                                Image(systemName: "chevron.right")
                                    .foregroundStyle(Color.textSecondary)
                            }
                            .padding()
                            .background(
                                RoundedRectangle(cornerRadius: 16)
                                    .fill(.ultraThinMaterial)
                            )
                        }
                        .buttonStyle(.plain)
                    }
                }
                .padding()
            }
        }
        .navigationTitle(module.title)
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            hasCompleted = progressManager.isComplete(moduleId: module.id)
        }
    }
    
    /// The next lesson in the same category, in the order of lessons.json.
    private var nextLesson: LearningModule? {
        let lessons = LearnVM.bundledLessons.filter { $0.category == module.category }
        guard let index = lessons.firstIndex(where: { $0.id == module.id }),
              lessons.indices.contains(index + 1) else { return nil }
        return lessons[index + 1]
    }

    @ViewBuilder
    private var keywordsSection: some View {
        if !module.keywords.isEmpty {
            VStack(alignment: .leading, spacing: 12) {
                PremiumSectionHeader(
                title: "section.lessonDetail.1.title".localized,
                subtitle: "section.lessonDetail.1.subtitle".localized
            )
                
                FlowLayout(spacing: 8) {
                    ForEach(module.keywords, id: \.self) { keyword in
                        Text(keyword)
                            .font(.caption)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(Color.purple.opacity(0.2))
                            .clipShape(Capsule())
                    }
                }
            }
            .padding()
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(
                RoundedRectangle(cornerRadius: 16)
                    .fill(.ultraThinMaterial)
            )
        }
    }
    
    private var completeButton: some View {
        Button {
            withAnimation(.spring()) {
                hasCompleted = true
            }
            progressManager.markComplete(moduleId: module.id)
            HapticManager.notification(.success)
        } label: {
            HStack {
                Image(systemName: hasCompleted ? "tern.lessonDetail.0a".localized : "tern.lessonDetail.0b".localized)
                Text(hasCompleted ? "tern.lessonDetail.1a".localized : "tern.lessonDetail.1b".localized)
            }
            .font(.headline)
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity)
            .padding(.vertical, 16)
            .background(
                Capsule()
                    .fill(hasCompleted ? Color.green : Color.purple)
            )
        }
        .disabled(hasCompleted)
        .padding(.top, 8)
    }
}

// MARK: - Key points

struct LessonTakeawaysCard: View {
    let takeaways: [String]

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            PremiumSectionHeader(
                title: "Key points",
                subtitle: "What to remember from this lesson."
            )

            ForEach(Array(takeaways.enumerated()), id: \.offset) { _, point in
                HStack(alignment: .top, spacing: 10) {
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(Color.accentPrimary)
                        .accessibilityHidden(true)
                    Text(point)
                        .font(.subheadline)
                        .foregroundStyle(Color.textPrimary)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(.ultraThinMaterial)
        )
    }
}

// MARK: - Quick check

struct LessonQuizCard: View {
    let questions: [LessonQuizQuestion]
    /// Chosen option for each question, by question index.
    @State private var picked: [Int: Int] = [:]

    private var score: Int {
        picked.filter { questions.indices.contains($0.key) && questions[$0.key].answer == $0.value }.count
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            PremiumSectionHeader(
                title: "Quick check",
                subtitle: "Tap an answer to see if you've got it."
            )

            ForEach(Array(questions.enumerated()), id: \.offset) { qIndex, question in
                VStack(alignment: .leading, spacing: 8) {
                    Text(question.question)
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(Color.textPrimary)
                        .fixedSize(horizontal: false, vertical: true)

                    ForEach(Array(question.options.enumerated()), id: \.offset) { oIndex, option in
                        optionButton(option, qIndex: qIndex, oIndex: oIndex, answer: question.answer)
                    }

                    if let choice = picked[qIndex] {
                        Text((choice == question.answer ? "Right. " : "Not quite. ") + question.explanation)
                            .font(.caption)
                            .foregroundStyle(Color.textSecondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
            }

            if picked.count == questions.count {
                HStack {
                    Text("\(score) of \(questions.count) right")
                        .font(.subheadline.weight(.semibold))
                    Spacer()
                    Button("Try again") {
                        withAnimation { picked = [:] }
                    }
                    .font(.subheadline)
                }
            }
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(.ultraThinMaterial)
        )
    }

    private func optionButton(_ option: String, qIndex: Int, oIndex: Int, answer: Int) -> some View {
        let choice = picked[qIndex]
        let answered = choice != nil
        let isRight = oIndex == answer
        let isChosen = choice == oIndex
        let tint: Color = !answered ? .white.opacity(0.08)
            : isRight ? .green.opacity(0.25)
            : isChosen ? .red.opacity(0.25)
            : .white.opacity(0.05)

        return Button {
            guard !answered else { return }
            withAnimation(.easeOut(duration: 0.2)) { picked[qIndex] = oIndex }
            HapticManager.notification(isRight ? .success : .warning)
        } label: {
            HStack {
                Text(option)
                    .font(.subheadline)
                    .foregroundStyle(Color.textPrimary)
                    .multilineTextAlignment(.leading)
                Spacer()
                if answered && isRight {
                    Image(systemName: "checkmark.circle.fill").foregroundStyle(.green)
                } else if isChosen {
                    Image(systemName: "xmark.circle.fill").foregroundStyle(.red)
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
            .background(RoundedRectangle(cornerRadius: 10).fill(tint))
        }
        .buttonStyle(.plain)
        .accessibilityLabel(option)
        .accessibilityValue(answered ? (isRight ? "Right answer" : isChosen ? "Your answer, not right" : "") : "")
    }
}

// MARK: - Preview

#Preview {
    NavigationStack {
        LessonDetailView(module: LearningModule(
            id: "astro-1",
            title: "What is Astrology?",
            description: "Understanding the cosmic language",
            category: "astrology",
            difficulty: "beginner",
            durationMinutes: 5,
            content: "Astrology is an ancient practice that studies the positions and movements of celestial bodies.",
            keywords: ["astrology", "basics", "introduction"],
            relatedModules: nil
        ))
        .environment(AppStore.shared)
    }
    .preferredColorScheme(.dark)
}



/// Renders lesson text: blank-line-separated blocks, where a block starting
/// "## " is a heading, a block of "• " lines is a bullet list, and anything
/// else is a paragraph. (lessons.json uses exactly this markup.)
struct LessonBody: View {
    let content: String

    private enum Block: Hashable {
        case heading(String)
        case bullets([String])
        case paragraph(String)
    }

    private var blocks: [Block] {
        content.components(separatedBy: "\n\n").compactMap { raw in
            let block = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !block.isEmpty else { return nil }
            if block.hasPrefix("## ") {
                return .heading(String(block.dropFirst(3)))
            }
            let lines = block.components(separatedBy: "\n")
            if lines.allSatisfy({ $0.hasPrefix("• ") }) {
                return .bullets(lines.map { String($0.dropFirst(2)) })
            }
            return .paragraph(block)
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            ForEach(Array(blocks.enumerated()), id: \.offset) { _, block in
                switch block {
                case .heading(let text):
                    Text(text)
                        .font(.headline)
                        .foregroundStyle(Color.textPrimary)
                        .padding(.top, 6)
                        .accessibilityAddTraits(.isHeader)
                case .bullets(let items):
                    VStack(alignment: .leading, spacing: 8) {
                        ForEach(Array(items.enumerated()), id: \.offset) { _, item in
                            HStack(alignment: .firstTextBaseline, spacing: 8) {
                                Text("•")
                                Text(item)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                        }
                    }
                    .font(.body)
                    .foregroundStyle(Color.textSecondary)
                case .paragraph(let text):
                    Text(text)
                        .font(.body)
                        .foregroundStyle(Color.textSecondary)
                        .lineSpacing(6)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
