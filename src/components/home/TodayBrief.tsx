import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useDayBrief } from '../../hooks/useDayBrief';
import { describeMoon, useMoonNow } from '../../hooks/useMoonNow';
import type { SavedProfile } from '../../types';
import { parseCalendarDate } from '../../utils/dates';
import { toProfilePayload } from '../../utils/profilePayload';
import {
  calendarDay,
  cycleGuidance,
  energyLabel,
  firstSentence,
  nextMove,
  personalCycles,
  personalDayText,
  sunSignOf,
} from '../../utils/todayBrief';
import { WeeklyVibe } from '../WeeklyVibe';
import './TodayBrief.css';

const SCRUB_DAYS = 7;
const SCRUB_DELAY_MS = 400;

const longDate = (date: string) =>
  parseCalendarDate(date).toLocaleDateString(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  });

/** The home page for someone with a profile. */
export function TodayBrief({ profile }: { profile: SavedProfile }) {
  const payload = useMemo(() => toProfilePayload(profile), [profile]);
  const [now] = useState(() => new Date());
  const [offset, setOffset] = useState(0);
  const [shownOffset, setShownOffset] = useState(0);
  const [attempt, setAttempt] = useState(0);

  // Wait for the slider to settle: each day passed over would cost requests.
  useEffect(() => {
    if (offset === shownOffset) return undefined;
    const timer = window.setTimeout(() => setShownOffset(offset), SCRUB_DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [offset, shownOffset]);

  const date = calendarDay(profile.timezone, shownOffset, now);
  const { brief, loading } = useDayBrief(payload, date, attempt);
  const { moon, failed: moonFailed } = useMoonNow();

  const sign = sunSignOf(profile.date_of_birth);
  const cycles = personalCycles(profile.date_of_birth, date);
  const reading = brief?.reading ?? null;
  const summary = reading?.sections[0]?.summary;
  const headline = loading
    ? 'Reading your day…'
    : summary
    ? firstSentence(summary)
    : `${sign} Sun in focus`;
  const move = nextMove(profile, {
    hasReading: brief !== null,
    advice: brief?.features?.mood_forecast?.description,
  });

  const chips = [
    shownOffset === 0 && moon ? moon.phase_name : null,
    `Personal day ${cycles.day}`,
    reading?.overall_score != null ? energyLabel(reading.overall_score) : null,
  ].filter(Boolean) as string[];

  const scrubbedDate = calendarDay(profile.timezone, offset, now);
  const scrubbedCycles = personalCycles(profile.date_of_birth, scrubbedDate);
  const scrubbedReady = offset === shownOffset && !loading;

  return (
    <div className="today-brief">
      <div className="today-brief__header">
        <p className="today-brief__date">{longDate(date)}</p>
        <h1>Your Cosmic Blueprint</h1>
        <p className="today-brief__who">
          {profile.name} · <Link to="/profile">change profile</Link>
        </p>
      </div>

      <section className="today-brief__card today-brief__snapshot" aria-label="Today's snapshot">
        <p className="today-brief__eyebrow">Sun in {sign}</p>
        <h2 aria-live="polite">{headline}</h2>
        <p>{cycleGuidance(cycles)}</p>
        <ul className="today-brief__chips">
          {chips.map((chip) => (
            <li key={chip}>{chip}</li>
          ))}
        </ul>
        {reading?.birth_time_assumed && (
          <p className="today-brief__note">Estimated: this profile has no birth time.</p>
        )}
        {brief?.readingFailed && (
          <p className="today-brief__note" role="alert">
            Today&apos;s reading is unavailable right now.{' '}
            <button type="button" onClick={() => setAttempt((n) => n + 1)}>
              Try again
            </button>
          </p>
        )}
        {payload.location && (
          <Link className="today-brief__link" to="/reading">
            Open the full reading →
          </Link>
        )}
      </section>

      <section className="today-brief__card today-brief__move" aria-label="Next move">
        <div>
          <p className="today-brief__eyebrow">{move.label}</p>
          <h2>{move.title}</h2>
          <p>{move.subtitle}</p>
        </div>
        <Link className="home-button home-button--primary" to={move.to}>
          {move.cta}
        </Link>
      </section>

      <div className="today-brief__tiles">
        <Link className="today-brief__card today-brief__tile" to="/numerology">
          <span className="today-brief__eyebrow">Personal day</span>
          <strong>{cycles.day}</strong>
          <span>{personalDayText(cycles.day)}</span>
        </Link>
        <Link className="today-brief__card today-brief__tile" to="/tools">
          <span className="today-brief__eyebrow">Moon now</span>
          <strong>{moon ? `${moon.emoji} ${moon.phase_name}` : '—'}</strong>
          <span>
            {moon ? describeMoon(moon) : moonFailed ? 'Moon data is unavailable.' : 'Loading…'}
          </span>
        </Link>
      </div>

      <nav className="today-brief__actions" aria-label="Quick actions">
        <Link to="/charts">Birth chart</Link>
        <Link to="/tools">Timing advisor</Link>
        <Link to="/journal">Journal</Link>
      </nav>

      <WeeklyVibe profile={payload} />

      <details className="today-brief__card today-brief__scrub">
        <summary>
          <strong>Advanced timing</strong>
          <span>See how the days around today shift before you act.</span>
        </summary>
        <label>
          <span>Day to preview</span>
          <input
            type="range"
            min={-SCRUB_DAYS}
            max={SCRUB_DAYS}
            step={1}
            value={offset}
            aria-valuetext={longDate(scrubbedDate)}
            onChange={(event) => setOffset(Number(event.target.value))}
          />
        </label>
        <div
          className={`today-brief__preview${scrubbedReady ? '' : ' today-brief__preview--loading'}`}
        >
          <p className="today-brief__eyebrow">
            {longDate(scrubbedDate)} · Personal day {scrubbedCycles.day}
          </p>
          <p>{scrubbedReady ? headline : 'Loading that day…'}</p>
          <p className="today-brief__note">{personalDayText(scrubbedCycles.day)}</p>
        </div>
        {offset !== 0 && (
          <button type="button" className="btn-secondary" onClick={() => setOffset(0)}>
            Back to today
          </button>
        )}
      </details>
    </div>
  );
}

export default TodayBrief;
