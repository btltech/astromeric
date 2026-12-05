import { describe, expect, it } from 'vitest';
import {
  calendarDay,
  cycleGuidance,
  energyLabel,
  firstSentence,
  nextMove,
  personalCycles,
  sunSignOf,
} from '../utils/todayBrief';
import type { SavedProfile } from '../types';

const profile: SavedProfile = {
  id: -1,
  name: 'Ada',
  date_of_birth: '1990-04-12',
  time_of_birth: '08:30',
  latitude: 6.45,
  longitude: 3.39,
  timezone: 'Africa/Lagos',
};

describe('daily brief rules', () => {
  it('works out the day in the profile’s timezone, across a year end', () => {
    const now = new Date('2026-12-31T23:30:00Z');
    expect(calendarDay('Africa/Lagos', 0, now)).toBe('2027-01-01');
    expect(calendarDay('America/New_York', 0, now)).toBe('2026-12-31');
    expect(calendarDay('America/New_York', 1, now)).toBe('2027-01-01');
    expect(calendarDay('Africa/Lagos', -7, now)).toBe('2026-12-25');
    expect(calendarDay('Not/AZone', 0, now)).toMatch(/^202[67]-\d\d-\d\d$/);
  });

  it('matches the server’s sign boundaries', () => {
    expect(sunSignOf('1990-01-19')).toBe('Capricorn');
    expect(sunSignOf('1990-01-20')).toBe('Aquarius');
    expect(sunSignOf('1990-03-20')).toBe('Pisces');
    expect(sunSignOf('1990-03-21')).toBe('Aries');
    expect(sunSignOf('1990-12-21')).toBe('Sagittarius');
    expect(sunSignOf('1990-12-22')).toBe('Capricorn');
  });

  it('counts personal cycles as the app and server do', () => {
    // The live server gave personal day 6 for this birth date on this day.
    expect(personalCycles('1990-04-12', '2026-12-04')).toEqual({ year: 8, month: 2, day: 6 });
  });

  it('keeps a quiet day quiet', () => {
    expect(cycleGuidance({ day: 7, month: 1, year: 1 })).toContain('asks you to pause');
    expect(cycleGuidance({ day: 6, month: 2, year: 8 })).toContain('patience and cooperation');
    expect(cycleGuidance({ day: 8, month: 2, year: 8 })).toContain('rewards decisive moves');
  });

  it('shortens text and grades the day', () => {
    expect(firstSentence('Act now. Then rest.')).toBe('Act now.');
    expect(firstSentence('No full stop')).toBe('No full stop');
    expect([energyLabel(7), energyLabel(4), energyLabel(3.9)]).toEqual([
      'Strong flow',
      'Steady energy',
      'Quieter day',
    ]);
  });

  it('suggests the next move in the app’s order', () => {
    const title = (p: SavedProfile, hasReading: boolean, advice?: string) =>
      nextMove(p, { hasReading, advice }).title;
    expect(title({ ...profile, latitude: null }, true)).toBe('Add your birth place');
    expect(title({ ...profile, time_of_birth: null }, true)).toBe('Add your birth time');
    expect(title(profile, false)).toBe('Open your daily guide');
    expect(title(profile, true, 'Rest well.')).toBe('Keep today’s cue close');
    expect(title(profile, true)).toBe('Review your timing');
    expect(nextMove(profile, { hasReading: true, advice: 'a'.repeat(120) }).subtitle).toHaveLength(
      96
    );
  });
});
