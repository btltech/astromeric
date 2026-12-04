import { beforeEach, describe, expect, it } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import React from 'react';
import { SavedProfileList } from '../components/SavedProfileList';
import { useStore } from '../store/useStore';
import type { SavedProfile } from '../types';
import { addAnonReading, getAnonReadings } from '../utils/anonReadingStorage';
import {
  getLocalJournalProfileKey,
  getLocalJournalRecords,
  saveLocalJournalEntry,
} from '../utils/localJournalStorage';

const makeProfile = (overrides: Partial<SavedProfile> = {}): SavedProfile => ({
  id: -1,
  name: 'Ada',
  date_of_birth: '1990-04-12',
  time_of_birth: null,
  place_of_birth: 'Lagos, Nigeria',
  latitude: 6.45,
  longitude: 3.39,
  timezone: 'Africa/Lagos',
  ...overrides,
});

const fileHistory = (profile: SavedProfile) => {
  saveLocalJournalEntry(
    getLocalJournalProfileKey(profile),
    'reading-1',
    { scope: 'daily', date: '2026-12-04', title: 'Daily reading', contentSummary: '' },
    'A good day'
  );
  addAnonReading({
    scope: 'daily',
    date: '2026-12-04',
    profile: {
      name: profile.name,
      date_of_birth: profile.date_of_birth,
      time_of_birth: profile.time_of_birth ?? undefined,
      timezone: profile.timezone ?? undefined,
    },
    content: {},
  });
};

const journalOf = (profile: SavedProfile) =>
  getLocalJournalRecords(getLocalJournalProfileKey(profile));

describe('editing and deleting browser profiles', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    useStore.setState({ profiles: [], sessionProfile: null, selectedProfileId: null });
  });

  it('saves new birth details and keeps the history with the profile', () => {
    const profile = makeProfile();
    useStore.setState({ profiles: [profile], selectedProfileId: -1 });
    fileHistory(profile);
    render(<SavedProfileList />);

    fireEvent.click(screen.getByRole('button', { name: 'Edit Ada' }));
    fireEvent.change(screen.getByLabelText('Birth time (leave empty if unknown)'), {
      target: { value: '08:30' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }));

    const [saved] = useStore.getState().profiles;
    expect(saved.time_of_birth).toBe('08:30');
    expect(saved.place_of_birth).toBe('Lagos, Nigeria');
    expect(journalOf(saved)).toHaveLength(1);
    expect(journalOf(profile)).toHaveLength(0);
    expect(getAnonReadings()[0].profile?.time_of_birth).toBe('08:30');
  });

  it('can remove a birthplace', () => {
    useStore.setState({ profiles: [makeProfile()] });
    render(<SavedProfileList />);

    fireEvent.click(screen.getByRole('button', { name: 'Edit Ada' }));
    fireEvent.click(screen.getByRole('button', { name: 'Remove birthplace' }));
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }));

    expect(useStore.getState().profiles[0]).toMatchObject({
      place_of_birth: null,
      latitude: null,
      longitude: null,
      timezone: null,
    });
  });

  it('asks for a name before saving', () => {
    useStore.setState({ profiles: [makeProfile()] });
    render(<SavedProfileList />);

    fireEvent.click(screen.getByRole('button', { name: 'Edit Ada' }));
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: '  ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }));

    expect(screen.getByRole('alert').textContent).toBe('Enter a name.');
    expect(useStore.getState().profiles[0].name).toBe('Ada');
  });

  it('deletes a profile and its history only after confirming', () => {
    const profile = makeProfile();
    const other = makeProfile({ id: -2, name: 'Grace' });
    useStore.setState({ profiles: [profile, other], selectedProfileId: -1 });
    fileHistory(profile);
    fileHistory(other);
    render(<SavedProfileList />);

    fireEvent.click(screen.getByRole('button', { name: 'Delete Ada' }));
    fireEvent.click(screen.getByRole('button', { name: 'Keep it' }));
    expect(useStore.getState().profiles).toHaveLength(2);

    fireEvent.click(screen.getByRole('button', { name: 'Delete Ada' }));
    fireEvent.click(screen.getByRole('button', { name: 'Yes, delete' }));

    expect(useStore.getState().profiles).toEqual([other]);
    expect(useStore.getState().selectedProfileId).toBeNull();
    expect(journalOf(profile)).toHaveLength(0);
    expect(journalOf(other)).toHaveLength(1);
    expect(getAnonReadings().map((reading) => reading.profile?.name)).toEqual(['Grace']);
  });

  it('keeps history that another profile with the same details still uses', () => {
    const profile = makeProfile();
    const twin = makeProfile({ id: -2 });
    useStore.setState({ profiles: [profile, twin] });
    fileHistory(profile);
    render(<SavedProfileList />);

    fireEvent.click(screen.getAllByRole('button', { name: 'Delete Ada' })[0]);
    fireEvent.click(screen.getByRole('button', { name: 'Yes, delete' }));

    expect(journalOf(twin)).toHaveLength(1);
    expect(getAnonReadings()).toHaveLength(1);
  });

  it('deletes a session profile', () => {
    useStore.getState().setSessionProfile(makeProfile());
    render(<SavedProfileList />);

    fireEvent.click(screen.getByRole('button', { name: 'Delete Ada' }));
    fireEvent.click(screen.getByRole('button', { name: 'Yes, delete' }));

    expect(useStore.getState().sessionProfile).toBeNull();
    expect(screen.getByText('No profiles yet.')).toBeTruthy();
  });

  it('offers no editing for account profiles', () => {
    useStore.setState({ profiles: [makeProfile({ id: 7 })] });
    render(<SavedProfileList />);

    expect(screen.queryByRole('button', { name: 'Edit Ada' })).toBeNull();
    expect(screen.getByText(/Account profiles cannot be edited/)).toBeTruthy();
  });
});
