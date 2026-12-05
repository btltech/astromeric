/**
 * Keeps replies for the browser session. Website visitors have a daily request
 * limit, so reloading the home page must not ask the server again each time.
 */
const PREFIX = 'astro-cache:';
const ONE_HOUR = 60 * 60 * 1000;

export async function cachedForSession<T>(
  key: string,
  load: () => Promise<T>,
  maxAgeMs = ONE_HOUR
): Promise<T> {
  try {
    const stored = sessionStorage.getItem(PREFIX + key);
    if (stored) {
      const { at, value } = JSON.parse(stored) as { at: number; value: T };
      if (Date.now() - at < maxAgeMs) return value;
    }
  } catch {
    /* no storage, or an unreadable entry: ask the server */
  }

  const value = await load(); // a failure is not stored
  try {
    sessionStorage.setItem(PREFIX + key, JSON.stringify({ at: Date.now(), value }));
  } catch {
    /* storage full or blocked */
  }
  return value;
}

export function clearSessionCache() {
  try {
    Object.keys(sessionStorage)
      .filter((key) => key.startsWith(PREFIX))
      .forEach((key) => sessionStorage.removeItem(key));
  } catch {
    /* no storage */
  }
}
