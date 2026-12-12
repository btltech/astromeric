package com.astromeric.android.feature.learn

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.Divider
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.remember
import androidx.compose.foundation.background
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.TextButton
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.astromeric.android.R
import com.astromeric.android.core.model.LearningModuleData
import com.astromeric.android.core.model.LessonQuizQuestionData
import com.astromeric.android.core.ui.PremiumContentCard

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LessonDetailScreen(
    module: LearningModuleData,
    isCompleted: Boolean,
    onToggleCompleted: () -> Unit,
    onBack: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(module.title, maxLines = 1) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = stringResource(R.string.action_back))
                    }
                },
            )
        },
        modifier = modifier,
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .padding(innerPadding)
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            // Header card
            PremiumContentCard(
                title = module.title,
                body = module.description,
            ) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        AssistChip(onClick = {}, label = { Text(module.category.toDisplayLabel()) })
                        AssistChip(onClick = {}, label = { Text(module.difficulty.toDisplayLabel()) })
                        AssistChip(onClick = {}, label = { Text("${module.durationMinutes} min") })
                    }
                    if (module.keywords.isNotEmpty()) {
                        Text(
                            stringResource(R.string.learning_keywords_format, module.keywords.joinToString()),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
            }

            // Full content
            if (module.content.isNotBlank()) {
                PremiumContentCard(title = stringResource(R.string.lesson_detail_content_title)) {
                        HorizontalDivider()
                        // Render content as paragraphs split by double newline
                        module.content.split("\n\n").filter { it.isNotBlank() }.forEach { paragraph ->
                            if (paragraph.trimStart().startsWith("# ")) {
                                Text(
                                    paragraph.trimStart().removePrefix("# ").trim(),
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.SemiBold,
                                )
                            } else if (paragraph.trimStart().startsWith("## ")) {
                                Text(
                                    paragraph.trimStart().removePrefix("## ").trim(),
                                    style = MaterialTheme.typography.titleSmall,
                                    fontWeight = FontWeight.Medium,
                                )
                            } else if (paragraph.trimStart().startsWith("- ") || paragraph.trimStart().startsWith("• ")) {
                                paragraph.lines().filter { it.isNotBlank() }.forEach { line ->
                                    Text(
                                        line.trimStart().removePrefix("-").removePrefix("•").trim().let { "• $it" },
                                        style = MaterialTheme.typography.bodyMedium,
                                    )
                                }
                            } else {
                                Text(paragraph.trim(), style = MaterialTheme.typography.bodyMedium)
                            }
                        }
                }
            }

            module.takeaways?.takeIf { it.isNotEmpty() }?.let { points ->
                PremiumContentCard(title = stringResource(R.string.lesson_detail_key_points_title)) {
                    points.forEach { point ->
                        Text("✓ $point", style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }

            module.quiz?.takeIf { it.isNotEmpty() }?.let { questions ->
                LessonQuizCard(moduleId = module.id, questions = questions)
            }

            // Related modules
            if (module.relatedModules.isNotEmpty()) {
                PremiumContentCard(title = stringResource(R.string.lesson_detail_related_topics_title)) {
                        module.relatedModules.forEach { related ->
                            Text("• $related", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                }
            }

            // Complete / mark button
            if (isCompleted) {
                OutlinedButton(
                    onClick = onToggleCompleted,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Icon(Icons.Filled.CheckCircle, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                    Text(stringResource(R.string.lesson_detail_completed_mark_incomplete))
                }
            } else {
                Button(
                    onClick = onToggleCompleted,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(stringResource(R.string.lesson_detail_mark_complete))
                }
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}

private fun String.toDisplayLabel(): String =
    replace('_', ' ').replace('-', ' ')
        .split(' ')
        .filter { it.isNotBlank() }
        .joinToString(" ") { it.replaceFirstChar(Char::uppercase) }

@Composable
private fun LessonQuizCard(moduleId: String, questions: List<LessonQuizQuestionData>) {
    // Chosen option per question index; a new lesson starts fresh.
    val picked = remember(moduleId) { mutableStateMapOf<Int, Int>() }
    PremiumContentCard(
        title = stringResource(R.string.lesson_detail_quiz_title),
        body = stringResource(R.string.lesson_detail_quiz_hint),
    ) {
        questions.forEachIndexed { qIndex, question ->
            Text(question.question, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Medium)
            val choice = picked[qIndex]
            question.options.forEachIndexed { oIndex, option ->
                val answered = choice != null
                val tint = when {
                    !answered -> MaterialTheme.colorScheme.surfaceVariant
                    oIndex == question.answer -> Color(0x5522C55E)
                    oIndex == choice -> Color(0x55EF4444)
                    else -> MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f)
                }
                val mark = when {
                    answered && oIndex == question.answer -> "  ✓"
                    oIndex == choice -> "  ✗"
                    else -> ""
                }
                TextButton(
                    onClick = { if (!answered) picked[qIndex] = oIndex },
                    enabled = !answered,
                    modifier = Modifier
                        .fillMaxWidth()
                        .background(tint, RoundedCornerShape(10.dp)),
                ) {
                    Text(
                        option + mark,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurface,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
            if (choice != null) {
                val prefix = stringResource(
                    if (choice == question.answer) R.string.lesson_detail_quiz_right else R.string.lesson_detail_quiz_wrong,
                )
                Text(
                    "$prefix ${question.explanation}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            Spacer(modifier = Modifier.height(4.dp))
        }
        if (picked.size == questions.size) {
            val right = questions.withIndex().count { (index, q) -> picked[index] == q.answer }
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Text(
                    stringResource(R.string.lesson_detail_quiz_score, right, questions.size),
                    style = MaterialTheme.typography.titleSmall,
                )
                OutlinedButton(onClick = { picked.clear() }) {
                    Text(stringResource(R.string.lesson_detail_quiz_retry))
                }
            }
        }
    }
}
