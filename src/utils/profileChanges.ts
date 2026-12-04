/**
 * Editing and deleting the profiles kept in this browser. Reading history and
 * journal entries are filed under the profile's name and birth details, so they
 * have to move or go with it.
 */
import { useStore } from '../store/useStore';
import type { SavedProfile } from '../types';
import { moveAnonReadings, removeAnonReadings } from './anonReadingStorage';
import { getLocalJournalProfileKey, replaceLocalJournalProfileKey } from './localJournalStorage';
import { clearSessionCache } from './sessionCache';

/** True when another profile is filed under the same name and birth details. */
function isHistoryShared(profile: SavedProfile) {
  const { profiles, sessionProfile } = useStore.getState();
  const key = getLocalJournalProfileKey(profile);
  return [...profiles, sessionProfile].some(
    (other) => other && other.id !== profile.id && getLocalJournalProfileKey(other) === key
  );
}

/** Results held in memory were worked out from the old details. */
function clearResults() {
  clearSessionCache(); // saved replies carry the old details
  const state = useStore.getState();
  state.setResult(null);
  state.setNumerologyProfile(null);
  state.setCompatibilityResult(null);
}

export function updateBrowserProfile(original: SavedProfile, next: SavedProfile) {
  const oldKey = getLocalJournalProfileKey(original);
  const newKey = getLocalJournalProfileKey(next);
  if (oldKey !== newKey && !isHistoryShared(original)) {
    replaceLocalJournalProfileKey(oldKey, newKey);
    moveAnonReadings(oldKey, next);
  }

  const state = useStore.getState();
  state.updateProfile(original.id, next);
  if (state.sessionProfile?.id === original.id) {
    state.setSessionProfile(next);
  }
  clearResults();
}

export function deleteBrowserProfile(profile: SavedProfile) {
  if (!isHistoryShared(profile)) {
    const key = getLocalJournalProfileKey(profile);
    replaceLocalJournalProfileKey(key, null);
    removeAnonReadings(key);
  }

  const state = useStore.getState();
  state.removeProfile(profile.id);
  if (state.sessionProfile?.id === profile.id) {
    state.setSessionProfile(null);
  }
  clearResults();
}
