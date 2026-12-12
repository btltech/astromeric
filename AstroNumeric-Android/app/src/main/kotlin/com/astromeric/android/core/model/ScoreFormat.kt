package com.astromeric.android.core.model

import java.util.Locale
import kotlin.math.roundToInt

/**
 * A 0-100 percentage. Compatibility and habit scores arrive out of 100, but
 * older saved values may be fractions (0-1), so both are accepted.
 */
fun percentOf(score: Number): Int {
    val value = score.toDouble()
    return (if (value <= 1.0) value * 100 else value).roundToInt().coerceIn(0, 100)
}

/** Daily, weekly and monthly forecast scores are out of 10, e.g. "6.6/10". */
fun outOfTen(score: Float): String = String.format(Locale.US, "%.1f/10", score)

/** Full sentences read better one per line than joined with commas. */
fun List<String>.asBullets(): String = joinToString("\n") { "• ${it.trim()}" }
