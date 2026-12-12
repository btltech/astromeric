package com.astromeric.android.core.data.repository

import com.astromeric.android.core.model.LocalHabitData
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class HabitMergeTest {
    private fun habit(id: String, name: String = "Habit $id") = LocalHabitData(
        id = id,
        name = name,
        category = "health",
        description = "",
        emoji = "🥗",
        currentStreak = 0,
        longestStreak = 0,
        completionRate = 0.0,
        isCompletedToday = false,
    )

    @Test
    fun keepsDeviceOnlyHabitsAndPrefersTheServerCopy() {
        val merged = HabitRepository.mergeHabits(
            remote = listOf(habit("1000001", "Run")),
            local = listOf(habit("1000001", "Old name"), habit("3"), habit("a1b2-local")),
        )
        assertEquals(listOf("1000001", "3", "a1b2-local"), merged.map { it.id })
        assertEquals("Run", merged.first().name)
    }

    @Test
    fun onlyNewServerIdsAreSynced() {
        assertTrue(HabitRepository.isServerHabitId("1000001"))
        assertFalse(HabitRepository.isServerHabitId("3"))
        assertFalse(HabitRepository.isServerHabitId("a1b2-local"))
    }
}
