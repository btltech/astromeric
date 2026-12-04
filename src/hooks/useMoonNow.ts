/** The Moon as it is now. */
import { useEffect, useState } from 'react';
import { fetchCurrentMoonPhase } from '../api/client';
import type { MoonPhaseInfo } from '../types';
import { cachedForSession } from '../utils/sessionCache';

export function useMoonNow() {
  const [moon, setMoon] = useState<MoonPhaseInfo | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    cachedForSession('moon', fetchCurrentMoonPhase)
      .then((value) => !cancelled && setMoon(value))
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, []);

  return { moon, failed };
}

export function describeMoon(moon: MoonPhaseInfo) {
  const lit = `${Math.round(moon.illumination)}% lit`;
  return moon.moon_sign ? `Moon in ${moon.moon_sign} · ${lit}` : lit;
}
