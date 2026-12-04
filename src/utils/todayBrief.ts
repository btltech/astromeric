/**
 * The home page's daily brief: the same rules the app's home screen uses
 * (HomeVM.swift and TodayRecommendation in ContentView.swift).
 */
import type { SavedProfile } from '../types';

/** A calendar day (YYYY-MM-DD) in the profile's timezone, shifted by whole days. */
export function calendarDay(timezone: string | null | undefined, offsetDays = 0, now = new Date()) {
  const format = (timeZone?: string) =>
    new Intl.DateTimeFormat('en-CA', {
      timeZone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    }).format(now);

  let today: string;
  try {
    today = format(timezone || undefined);
  } catch {
    today = format(); // an unknown timezone name: use the browser's own
  }
  const [year, month, day] = today.split('-').map(Number);
  return new Date(Date.UTC(year, month - 1, day + offsetDays)).toISOString().slice(0, 10);
}

// The month and day each sign starts on, in calendar order.
const SIGN_STARTS: Array<[number, number, string]> = [
  [1, 20, 'Aquarius'],
  [2, 19, 'Pisces'],
  [3, 21, 'Aries'],
  [4, 20, 'Taurus'],
  [5, 21, 'Gemini'],
  [6, 21, 'Cancer'],
  [7, 23, 'Leo'],
  [8, 23, 'Virgo'],
  [9, 23, 'Libra'],
  [10, 23, 'Scorpio'],
  [11, 22, 'Sagittarius'],
  [12, 22, 'Capricorn'],
];

export function sunSignOf(dateOfBirth: string) {
  const [, month, day] = dateOfBirth.split('-').map(Number);
  let sign = 'Capricorn'; // before 20 January
  for (const [startMonth, startDay, name] of SIGN_STARTS) {
    if (month > startMonth || (month === startMonth && day >= startDay)) sign = name;
  }
  return sign;
}

function toSingleDigit(value: number) {
  let n = value;
  while (n > 9) {
    n = String(n)
      .split('')
      .reduce((sum, digit) => sum + Number(digit), 0);
  }
  return n;
}

export function personalCycles(dateOfBirth: string, date: string) {
  const [, birthMonth, birthDay] = dateOfBirth.split('-').map(Number);
  const [year, month, day] = date.split('-').map(Number);
  const personalYear = toSingleDigit(birthMonth + birthDay + year);
  const personalMonth = toSingleDigit(personalYear + month);
  return { year: personalYear, month: personalMonth, day: toSingleDigit(personalMonth + day) };
}

const DAY_TEXT: Record<number, string> = {
  1: 'Start something — action pays off today',
  2: 'Listen more than you speak',
  3: 'Put your ideas out there',
  4: 'Focus on one practical task',
  5: 'Stay flexible, changes are coming',
  6: 'Help someone or handle home matters',
  7: 'Reflect, research, or rest — do not rush',
  8: 'Execute — your effort gets rewarded',
  9: 'Finish what needs finishing',
};

export const personalDayText = (day: number) => DAY_TEXT[day] ?? 'Take things one step at a time';

const DAY_TONE: Record<number, string> = {
  1: 'Good day to start. Pick one thing and take the first real step.',
  2: 'A cooperative day — listen, collaborate, and avoid forcing decisions.',
  3: 'Express yourself. Share ideas, write, or have the creative conversation you have been delaying.',
  4: 'A building day — focus on one practical task and see it through.',
  5: 'Expect the unexpected. Stay flexible and open to what comes up.',
  6: 'A responsibility day — attend to home, family, or someone who needs support.',
  7: 'A reflective day — research, plan quietly, and trust your intuition.',
  8: 'An execution day — your effort gets rewarded. Push forward on your most important goal.',
  9: 'A completion day — close open loops, finish lingering tasks, and let go of what is no longer useful.',
};

const YEAR_CONTEXT: Record<number, string> = {
  1: "Your Personal Year 1 is still in its opening chapter — today's action plants seeds.",
  2: 'Your Personal Year 2 rewards patience over force right now.',
  3: 'Your Personal Year 3 favours visibility — small wins build momentum.',
  4: 'Your Personal Year 4 asks for steady, consistent effort.',
  5: 'Your Personal Year 5 is about change — stay adaptable.',
  6: 'Your Personal Year 6 is centred on responsibility and repair.',
  7: 'Your Personal Year 7 is a year for inner development — depth over breadth.',
  8: 'Your Personal Year 8 rewards decisive moves.',
  9: 'Your Personal Year 9 is about completion and clearing — what no longer fits can go.',
};

const MONTH_CONTEXT: Record<number, string> = {
  1: 'This month opens a new cycle — a supportive window for beginnings.',
  2: 'This month favours patience and cooperation.',
  3: 'A creative month — expression and connection flow well now.',
  4: 'A grounding month — steady work pays off.',
  5: 'This month brings movement and change — stay nimble.',
  6: 'A month for home, family, service, and stability.',
  7: 'A quieter month — good for research, reflection, and refinement.',
  8: 'An ambitious month — execution and results are in focus.',
  9: 'A completion month — wrap up, release, and prepare to move forward.',
};

/** The day number sets the tone; the month or year adds context. */
export function cycleGuidance({ day, month, year }: { day: number; month: number; year: number }) {
  // Day 7 is a quiet day: never follow it with pushy language.
  if (day === 7) {
    const note =
      year === 1
        ? 'Your Personal Year 1 supports new beginnings, but today asks you to pause, think clearly, and refine what you have already started.'
        : YEAR_CONTEXT[year];
    return `Today is better for reflection, research, and quiet planning than rushing into action. ${note}`;
  }
  const context = [2, 4, 6, 9].includes(day) ? MONTH_CONTEXT[month] : YEAR_CONTEXT[year];
  return `${DAY_TONE[day]} ${context}`;
}

export function firstSentence(text: string) {
  const trimmed = text.trim();
  const end = /[.!?](\s|$)/.exec(trimmed);
  return end ? trimmed.slice(0, end.index + 1) : trimmed;
}

/** The reading's overall score runs from 0 to 10. */
export function energyLabel(score: number) {
  if (score >= 7) return 'Strong flow';
  if (score >= 4) return 'Steady energy';
  return 'Quieter day';
}

export interface NextMove {
  label: string;
  title: string;
  subtitle: string;
  cta: string;
  to: string;
}

export function nextMove(
  profile: SavedProfile,
  { hasReading, advice }: { hasReading: boolean; advice?: string }
): NextMove {
  if (profile.latitude == null || profile.longitude == null) {
    return {
      label: 'Sharpen chart',
      title: 'Add your birth place',
      subtitle: 'Your Sun sign is ready, but place and time unlock your chart and daily reading.',
      cta: 'Add birth place',
      to: '/profile',
    };
  }
  if (!profile.time_of_birth) {
    return {
      label: 'Sharpen chart',
      title: 'Add your birth time',
      subtitle: 'Unlock your rising sign, houses, and tighter timing windows with one update.',
      cta: 'Add birth time',
      to: '/profile',
    };
  }
  if (!hasReading) {
    return {
      label: 'Today',
      title: 'Open your daily guide',
      subtitle: 'Your chart, numbers, and live sky are ready for today.',
      cta: 'Open daily guide',
      to: '/reading',
    };
  }
  const cue = advice?.replace(/\s+/g, ' ').trim();
  if (cue) {
    return {
      label: 'Reflect',
      title: 'Keep today’s cue close',
      subtitle: cue.length > 96 ? `${cue.slice(0, 93)}...` : cue,
      cta: 'Open journal',
      to: '/journal',
    };
  }
  return {
    label: 'Recommended',
    title: 'Review your timing',
    subtitle: 'Use the live sky to place your most important call, launch, or conversation.',
    cta: 'Review timing',
    to: '/tools',
  };
}
