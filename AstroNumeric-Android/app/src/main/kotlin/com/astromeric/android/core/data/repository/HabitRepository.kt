package com.astromeric.android.core.data.repository

import com.astromeric.android.core.data.preferences.AppPreferencesStore
import com.astromeric.android.core.data.remote.AstroRemoteDataSource
import com.astromeric.android.core.model.CreateHabitRequestData
import com.astromeric.android.core.model.LocalHabitData
import com.astromeric.android.core.model.habitEmojiForCategory
import com.astromeric.android.core.model.toLocalHabit
import com.astromeric.android.core.model.toggledForToday
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import java.util.UUID

/**
 * Habits live on the device; the server keeps a copy per install, keyed by the
 * secret habits owner key. Habits the server doesn't know (made offline, or left
 * from the old shared server list) stay on the device and are never dropped.
 */
class HabitRepository(
    private val preferencesStore: AppPreferencesStore,
    private val remoteDataSource: AstroRemoteDataSource,
    private val habitsOwnerKey: () -> String?,
) {
    val localHabits: Flow<List<LocalHabitData>> = preferencesStore.localHabits

    private suspend fun ownerKey(): String? = withContext(Dispatchers.IO) { habitsOwnerKey() }

    suspend fun refreshHabits(): Result<List<LocalHabitData>> {
        val key = ownerKey() ?: return Result.success(preferencesStore.localHabitsValue())
        val result = remoteDataSource.listHabits(key)
            .map { remoteHabits ->
                mergeHabits(
                    remote = remoteHabits.map { it.toLocalHabit() },
                    local = preferencesStore.localHabitsValue(),
                )
            }

        result.onSuccess { habits ->
            preferencesStore.setLocalHabits(habits)
        }

        return result.recoverCatching {
            preferencesStore.localHabitsValue()
        }
    }

    suspend fun createHabit(
        name: String,
        category: String,
        description: String = "",
    ): Result<LocalHabitData> {
        val trimmedName = name.trim()
        val trimmedDescription = description.trim()

        val key = ownerKey()
        val remoteResult = if (key == null) {
            Result.failure(IllegalStateException("No habits owner key"))
        } else {
            remoteDataSource.createHabit(
                key,
                CreateHabitRequestData(
                    name = trimmedName,
                    category = category,
                    description = trimmedDescription,
                ),
            ).map { it.toLocalHabit() }
        }

        val localHabit = remoteResult.getOrElse {
            LocalHabitData(
                id = UUID.randomUUID().toString(),
                name = trimmedName,
                category = category,
                description = trimmedDescription,
                emoji = habitEmojiForCategory(category),
                currentStreak = 0,
                longestStreak = 0,
                completionRate = 0.0,
                isCompletedToday = false,
            )
        }

        preferencesStore.upsertLocalHabit(localHabit)
        return Result.success(localHabit)
    }

    suspend fun toggleHabitCompletion(habit: LocalHabitData): Result<LocalHabitData> {
        val updated = habit.toggledForToday()
        preferencesStore.upsertLocalHabit(updated)

        val key = ownerKey()
        if (!isServerHabitId(habit.id) || key == null) {
            return Result.success(updated)
        }

        return remoteDataSource.logHabitEntry(
            ownerKey = key,
            habitId = habit.id,
            completed = updated.isCompletedToday,
        ).map {
            updated.copy(
                currentStreak = it.streakDays,
                longestStreak = maxOf(updated.longestStreak, it.streakDays),
            )
        }.onSuccess { synced ->
            preferencesStore.upsertLocalHabit(synced)
        }.onFailure {
            preferencesStore.upsertLocalHabit(habit)
        }
    }

    suspend fun deleteHabit(habitId: String) {
        preferencesStore.deleteLocalHabit(habitId)
        // Otherwise the next refresh would bring it back from the server.
        val key = ownerKey()
        if (isServerHabitId(habitId) && key != null) {
            remoteDataSource.deleteHabit(key, habitId)
        }
    }

    companion object {
        /** The server numbers habits from this value up (see backend routers/habits.py). */
        const val SERVER_ID_OFFSET = 1_000_000L

        fun isServerHabitId(id: String): Boolean = (id.toLongOrNull() ?: 0L) >= SERVER_ID_OFFSET

        /** Server habits first (they carry the real streaks), then device-only ones. */
        fun mergeHabits(remote: List<LocalHabitData>, local: List<LocalHabitData>): List<LocalHabitData> {
            val remoteIds = remote.map { it.id }.toSet()
            return remote + local.filterNot { it.id in remoteIds }
        }
    }
}
