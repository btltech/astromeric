import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import {
  fetchCurrentMoonPhase,
  fetchDailyFeatures,
  fetchForecast,
  fetchWeeklyForecast,
} from '../api/client';
import { useStore } from '../store/useStore';
import type { SavedProfile } from '../types';
import { calendarDay } from '../utils/todayBrief';
import { HomeSupportView } from '../views/HomeSupportView';

vi.mock('../api/client', () => ({
  fetchCurrentMoonPhase: vi.fn(),
  fetchDailyFeatures: vi.fn(),
  fetchForecast: vi.fn(),
  fetchWeeklyForecast: vi.fn(),
}));

const profile: SavedProfile = {
  id: -1,
  name: 'Ada',
  date_of_birth: '1990-04-12',
  time_of_birth: '08:30',
  place_of_birth: 'Lagos, Nigeria',
  latitude: 6.45,
  longitude: 3.39,
  timezone: 'Africa/Lagos',
};

const day = (date: string, vibe: string) => ({
  date,
  score: 70,
  vibe,
  icon: '✨',
  recommendation: `${vibe} advice.`,
  overview: `${vibe} overview.`,
  embrace: ['Research'],
  avoid: ['Rushing'],
  best_time: '06:43 AM',
});

describe('home page daily brief', () => {
  const forecast = vi.mocked(fetchForecast);
  const features = vi.mocked(fetchDailyFeatures);
  const today = calendarDay('Africa/Lagos');
  const tomorrow = calendarDay('Africa/Lagos', 1);

  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
    useStore.setState({ profiles: [], sessionProfile: null, selectedProfileId: null });
    forecast
      .mockReset()
      .mockImplementation(
        async (_profile, _scope, date) =>
          ({ overall_score: 8, sections: [{ summary: `Forecast for ${date}. More.` }] } as never)
      );
    features
      .mockReset()
      .mockResolvedValue({ mood_forecast: { description: 'Call a friend.' } } as never);
    vi.mocked(fetchCurrentMoonPhase)
      .mockReset()
      .mockResolvedValue({
        phase_name: 'Last Quarter',
        emoji: '🌗',
        illumination: 23.5,
        moon_sign: 'Libra',
      } as never);
    vi.mocked(fetchWeeklyForecast)
      .mockReset()
      .mockResolvedValue({ days: [day(today, 'Calm'), day(tomorrow, 'Bold')] });
  });

  const renderHome = () =>
    render(
      <MemoryRouter>
        <HomeSupportView />
      </MemoryRouter>
    );

  it('shows visitors the real Moon and no made-up signal', async () => {
    renderHome();

    expect(await screen.findByText('🌗 Last Quarter')).toBeTruthy();
    expect(screen.queryByText(/Calm focus with one strong window/)).toBeNull();
    expect(forecast).not.toHaveBeenCalled();
  });

  it('shows today for someone with a profile', async () => {
    useStore.setState({ profiles: [profile] });
    renderHome();

    expect(await screen.findByRole('heading', { name: `Forecast for ${today}.` })).toBeTruthy();
    expect(screen.getByText('Sun in Aries')).toBeTruthy();
    expect(screen.getByText('Strong flow')).toBeTruthy();
    expect(screen.getByRole('heading', { name: 'Keep today’s cue close' })).toBeTruthy();
    expect(features).toHaveBeenCalledWith(expect.anything(), today);
  });

  it('does not ask the server again when the page is reopened', async () => {
    useStore.setState({ profiles: [profile] });
    const first = renderHome();
    await screen.findByRole('heading', { name: `Forecast for ${today}.` });
    await screen.findByText('Calm overview.');
    first.unmount();

    renderHome();
    await screen.findByRole('heading', { name: `Forecast for ${today}.` });

    expect(forecast).toHaveBeenCalledTimes(1);
    expect(fetchWeeklyForecast).toHaveBeenCalledTimes(1);
    expect(fetchCurrentMoonPhase).toHaveBeenCalledTimes(1);
  });

  it('loads another day from the slider', async () => {
    useStore.setState({ profiles: [profile] });
    renderHome();
    await screen.findByRole('heading', { name: `Forecast for ${today}.` });

    fireEvent.change(screen.getByLabelText('Day to preview'), { target: { value: '1' } });

    expect(
      await screen.findByRole('heading', { name: `Forecast for ${tomorrow}.` }, { timeout: 3000 })
    ).toBeTruthy();
  });

  it('shows the forecast of the week day that is picked', async () => {
    useStore.setState({ profiles: [profile] });
    renderHome();
    await screen.findByText('Calm overview.');

    const days = screen.getAllByRole('button', { pressed: false });
    fireEvent.click(days.find((button) => button.textContent?.includes('Bold'))!);

    expect(screen.getByText('Bold overview.')).toBeTruthy();
    expect(screen.queryByText('Calm overview.')).toBeNull();
  });

  it('asks for a birthplace instead of a forecast it cannot make', async () => {
    useStore.setState({ profiles: [{ ...profile, latitude: null, longitude: null }] });
    renderHome();

    expect(screen.getByRole('heading', { name: 'Add your birth place' })).toBeTruthy();
    expect(await screen.findByRole('heading', { name: 'Aries Sun in focus' })).toBeTruthy();
    expect(forecast).not.toHaveBeenCalled();
    expect(screen.queryByRole('link', { name: /full reading/ })).toBeNull();
  });

  it('can try again when the reading fails', async () => {
    forecast.mockRejectedValueOnce(new Error('Server busy'));
    useStore.setState({ profiles: [profile] });
    renderHome();

    await waitFor(() => expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy());
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));

    expect(await screen.findByRole('heading', { name: `Forecast for ${today}.` })).toBeTruthy();
  });
});
