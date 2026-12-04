import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { YearAheadView } from '../views/YearAheadView';
import { fetchYearAhead } from '../api/client';

vi.mock('../api/client', () => ({ fetchYearAhead: vi.fn() }));
const visitor = vi.hoisted(() => ({ profile: null as null | Record<string, unknown> }));

vi.mock('../hooks', () => ({
  useActiveProfile: () => ({
    activeProfile: visitor.profile,
    activeProfileSourceLabel: visitor.profile ? 'Saved on this device' : 'Guest defaults',
    hasActiveProfile: visitor.profile !== null,
  }),
}));

const forecast = (year: number) => ({
  year,
  personal_year: { number: 3, theme: `Theme ${year}`, description: '' },
  universal_year: { number: 1, theme: '' },
  solar_return: { date: `${year}-11-18`, description: '' },
  eclipses: { all: [], personal_impacts: [] },
  ingresses: [],
  monthly_forecasts: [],
  key_themes: [],
  advice: [],
});

describe('Year Ahead year picker', () => {
  const thisYear = new Date().getFullYear();
  const request = vi.mocked(fetchYearAhead);

  beforeEach(() => {
    visitor.profile = null;
    request.mockReset();
    request.mockImplementation(async (_profile, year) => forecast(year as number) as never);
  });

  const renderView = () =>
    render(
      <MemoryRouter>
        <YearAheadView />
      </MemoryRouter>
    );

  it('starts on this year and loads the year that is picked', async () => {
    renderView();
    expect(await screen.findByText(`Theme ${thisYear}`)).toBeTruthy();

    fireEvent.change(screen.getByLabelText('Year'), { target: { value: String(thisYear + 1) } });

    expect(await screen.findByText(`Theme ${thisYear + 1}`)).toBeTruthy();
    expect(request).toHaveBeenLastCalledWith(expect.anything(), thisYear + 1);
    expect(screen.queryByText(`Theme ${thisYear}`)).toBeNull();
  });

  it('does not show the old year when the new one fails, and can retry it', async () => {
    renderView();
    await screen.findByText(`Theme ${thisYear}`);
    request.mockRejectedValueOnce(new Error('Server busy'));

    fireEvent.change(screen.getByLabelText('Year'), { target: { value: String(thisYear + 1) } });

    expect(await screen.findByText('Server busy')).toBeTruthy();
    expect(screen.queryByText(`Theme ${thisYear}`)).toBeNull();

    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    await waitFor(() => expect(screen.getByText(`Theme ${thisYear + 1}`)).toBeTruthy());
  });

  it('says the forecast is a sample when there is no profile', async () => {
    renderView();
    await screen.findByText(`Theme ${thisYear}`);

    expect(screen.getByRole('note').textContent).toContain('Sample only.');
  });

  it('shows no sample note for a real profile', async () => {
    visitor.profile = { id: -1, name: 'Ada', date_of_birth: '1990-04-12' };
    renderView();
    await screen.findByText(`Theme ${thisYear}`);

    expect(screen.queryByRole('note')).toBeNull();
  });
});
