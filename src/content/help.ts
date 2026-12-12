/**
 * The user guide and FAQ shown on the Support page. Describe only what the
 * website does today; the iPhone app has its own help screens.
 */

export interface HelpEntry {
  title: string;
  body: string;
  /** Page on this site where the reader can try it. */
  link?: { to: string; label: string };
}

export interface HelpGroup {
  title: string;
  entries: HelpEntry[];
}

export const userGuide: HelpGroup[] = [
  {
    title: 'Getting started',
    entries: [
      {
        title: 'Create a profile',
        body: 'On the Daily Insight page, enter your name, birth date, birth time if you know it, and birthplace. Pick the birthplace from the suggestions so the right timezone is used. Tick "Save my profile for future readings" to keep it in this browser. Otherwise it lasts only for the current browser session.',
        link: { to: '/reading', label: 'Open Daily Insight' },
      },
      {
        title: 'Run a reading',
        body: 'Choose Daily, Weekly or Monthly. Under a finished reading you can ask a follow-up question, copy or share the reading, or download it as a PDF.',
        link: { to: '/reading', label: 'Open Daily Insight' },
      },
      {
        title: 'Your daily brief',
        body: "Once you have a profile, the home page shows today's headline, a suggested next move, your personal day, the Moon and the week ahead. Pick a day of the week to read it, or open Advanced timing to preview up to seven days back or ahead. The daily reading needs a birthplace.",
        link: { to: '/', label: 'Open Home' },
      },
    ],
  },
  {
    title: 'Charts and numbers',
    entries: [
      {
        title: 'Birth chart',
        body: 'Shows your Sun, Moon and Rising signs and where your planets fall by sign and house. Before you add a profile, the page shows a sample chart marked "Preview profile".',
        link: { to: '/charts', label: 'Open Birth Chart' },
      },
      {
        title: 'Numerology',
        body: 'Shows your core numbers, such as your Life Path, with your current timing cycles, lucky numbers and any karmic debts. The website uses the Pythagorean system.',
        link: { to: '/numerology', label: 'Open Numerology' },
      },
      {
        title: 'Compatibility',
        body: 'Compares two saved profiles. Create a profile for each person, then choose who to compare with.',
        link: { to: '/relationships', label: 'Open Compatibility' },
      },
      {
        title: 'Year Ahead',
        body: 'Choose a year, from two years back to two years ahead, to see your personal year, solar return date, key themes, a month-by-month view, eclipses and the slower planets changing sign.',
        link: { to: '/year-ahead', label: 'Open Year Ahead' },
      },
    ],
  },
  {
    title: 'Tools and learning',
    entries: [
      {
        title: 'Timing advisor',
        body: "Pick an activity, such as travel or a job interview, to see today's score, the best hours and a view of the week.",
        link: { to: '/tools', label: 'Open Timing' },
      },
      {
        title: 'Moon, daily snapshot and tarot',
        body: 'The Timing page also shows the current Moon phase, a daily snapshot and a tarot card draw. Tarot is a prompt for reflection, not a calculation from your chart.',
        link: { to: '/tools', label: 'Open Timing' },
      },
      {
        title: 'Lessons and glossary',
        body: 'Short lessons on astrology, numerology, the zodiac signs, the elements and timing (Moon phases, retrogrades, planetary hours, solar returns and the lunar nodes), with a searchable glossary. Each lesson ends with key points and a quick check. Your lesson progress is kept in this browser.',
        link: { to: '/learn', label: 'Open Learn' },
      },
      {
        title: 'Journal',
        body: 'Write reflections on your saved readings and note how things turned out. Without an account, entries stay in this browser.',
        link: { to: '/journal', label: 'Open Journal' },
      },
      {
        title: 'The Oracle',
        body: 'The Oracle, which answers yes-or-no questions by casting a chart for the moment you ask, is part of the iPhone app and is not available on the website.',
      },
    ],
  },
];

export const faq: HelpGroup[] = [
  {
    title: 'Profiles and your data',
    entries: [
      {
        title: 'Do I need an account?',
        body: 'No. You can create a profile and get readings without one. An account is optional and keeps profiles and readings available across devices.',
      },
      {
        title: 'Where are my birth details kept?',
        body: 'Without an account, your profile is kept in your browser, and your birth details are sent to our server to calculate each result. If you sign in and save a profile, it is also stored on our server.',
        link: { to: '/privacy-policy', label: 'Read the Privacy Policy' },
      },
      {
        title: "I don't know my birth time. What happens?",
        body: 'Leave it blank. Noon is assumed, so your Rising sign, houses and sometimes your Moon sign are only approximate; the chart marks these "(est.)". Your Sun sign and numerology are not affected.',
      },
      {
        title: 'How do I change my birth details?',
        body: 'Open the Profile page and choose Edit next to the profile. Saved readings and journal entries kept in this browser stay with it. Profiles saved to an account cannot be edited on the website yet.',
        link: { to: '/profile', label: 'Open Profile' },
      },
      {
        title: 'How do I delete my data?',
        body: "To delete one profile, open the Profile page and choose Delete. Its readings and journal entries kept in this browser are removed too. To remove everything kept in this browser, clear this site's data in your browser settings. For anything saved to an account, email support.",
        link: { to: '/profile', label: 'Open Profile' },
      },
      {
        title: 'Why did my profile disappear?',
        body: 'A profile created without ticking "Save my profile for future readings" lasts only for the current browser session. Private browsing windows and clearing site data also remove saved profiles.',
      },
    ],
  },
  {
    title: 'Readings and accuracy',
    entries: [
      {
        title: 'How are the charts calculated?',
        body: 'Planet positions are calculated with the Swiss Ephemeris. Houses use the Placidus system.',
      },
      {
        title: 'Why do birth time and place matter?',
        body: 'The Rising sign changes about every two hours and depends on where you were born. Two people born on the same day can have quite different charts.',
      },
      {
        title: 'Why is my Sun sign different from what I expected?',
        body: 'The Sun changes sign at a different moment each year. If you were born close to a change, your exact birth time and timezone decide which sign you have.',
      },
      {
        title: 'What do the scores mean?',
        body: 'Daily, weekly and monthly readings score out of 10, built from the transits to your chart and your numerology cycle; about 5 is an ordinary day. Timing and compatibility scores are percentages. Most pairs score in the 60s and 70s for compatibility. A score is a summary: the text around it explains why.',
      },
      {
        title: 'My Life Path number looks different elsewhere.',
        body: 'Check that your birth date is correct. Numerology systems and methods of adding the digits differ, so other calculators can give another result. The website uses the Pythagorean system.',
      },
    ],
  },
  {
    title: 'The guide and AI',
    entries: [
      {
        title: 'Is there AI on the website?',
        body: "Yes, in the follow-up question box under a reading. Each visitor gets one free AI answer a day while that day's free answers last. It is written by Google's Gemini service, which receives your question and your Sun, Moon and Rising signs, never your name or birth details. Other replies come from our built-in guide.",
      },
    ],
  },
  {
    title: 'Problems',
    entries: [
      {
        title: 'Something will not load.',
        body: 'Check your connection and reload the page. If it still fails, wait a few minutes and try again, then email support.',
      },
      {
        title: 'I see a message saying a limit was exceeded.',
        body: 'The website limits how many requests one connection can make in a day, and a single page can use several. Try again the next day.',
      },
    ],
  },
];
