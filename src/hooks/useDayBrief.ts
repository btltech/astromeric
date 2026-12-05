/** The reading and daily features for one profile on one day. */
import { useEffect, useState } from 'react';
import {
  fetchDailyFeatures,
  fetchForecast,
  type DailyFeaturesResponse,
  type ForecastResponse,
  type ProfilePayload,
} from '../api/client';
import { cachedForSession } from '../utils/sessionCache';

export interface DayBrief {
  reading: ForecastResponse | null;
  features: DailyFeaturesResponse | null;
  /** True when a reading was asked for and did not arrive. */
  readingFailed: boolean;
}

export function useDayBrief(profile: ProfilePayload, date: string, attempt: number) {
  const key = `${JSON.stringify(profile)}|${date}`;
  const requestKey = `${key}|${attempt}`;
  const [loaded, setLoaded] = useState<(DayBrief & { requestKey: string }) | null>(null);

  useEffect(() => {
    let cancelled = false;
    // A forecast needs a birthplace; without one there is nothing to ask for.
    const reading = profile.location
      ? cachedForSession(`reading|${key}`, () => fetchForecast(profile, 'daily', date))
      : Promise.resolve(null);
    const features = cachedForSession(`features|${key}`, () => fetchDailyFeatures(profile, date));

    Promise.allSettled([reading, features]).then(([r, f]) => {
      if (cancelled) return;
      setLoaded({
        requestKey,
        reading: r.status === 'fulfilled' ? r.value : null,
        features: f.status === 'fulfilled' ? f.value : null,
        readingFailed: r.status === 'rejected',
      });
    });

    return () => {
      cancelled = true;
    };
    // `requestKey` stands for the profile, the date and the attempt.
  }, [requestKey]);

  // Never show one day's answer under another day's date.
  const brief = loaded?.requestKey === requestKey ? loaded : null;
  return { brief, loading: brief === null };
}
