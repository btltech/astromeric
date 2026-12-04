import { describe, it, expect } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { HelpTopics } from '../components/HelpTopics';
import { faq, userGuide } from '../content/help';
import routeMeta from '../seo/routeMeta.json';

const renderHelp = () =>
  render(
    <MemoryRouter>
      <HelpTopics />
    </MemoryRouter>
  );

const search = (value: string) =>
  fireEvent.change(screen.getByLabelText('Search help'), { target: { value } });

describe('HelpTopics', () => {
  it('shows the user guide and the FAQ', () => {
    renderHelp();
    expect(screen.getByRole('heading', { name: 'User guide' })).toBeTruthy();
    expect(screen.getByRole('heading', { name: 'Frequently asked questions' })).toBeTruthy();
    expect(screen.getByText('How do I delete my data?')).toBeTruthy();
  });

  it('filters topics by the search text', () => {
    renderHelp();
    search('Swiss Ephemeris');
    expect(screen.getByText('How are the charts calculated?')).toBeTruthy();
    expect(screen.queryByText('How do I delete my data?')).toBeNull();
    expect(screen.queryByRole('heading', { name: 'User guide' })).toBeNull();
  });

  it('says so when nothing matches', () => {
    renderHelp();
    search('zzzz');
    expect(screen.getByRole('status').textContent).toContain('No help topics match');
  });

  it('only links to pages the site has', () => {
    const links = [...userGuide, ...faq]
      .flatMap((group) => group.entries)
      .flatMap((entry) => (entry.link ? [entry.link.to] : []));
    const pages = new Set([...Object.keys(routeMeta), '/journal', '/profile']);
    expect(links.filter((to) => !pages.has(to))).toEqual([]);
  });
});
