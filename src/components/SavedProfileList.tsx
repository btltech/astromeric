import React, { useState } from 'react';
import { useStore } from '../store/useStore';
import type { SavedProfile } from '../types';
import { deleteBrowserProfile, updateBrowserProfile } from '../utils/profileChanges';
import { ProfileEditForm } from './ProfileEditForm';

export function formatProfileMeta(profile: SavedProfile) {
  const bits = [profile.date_of_birth];

  if (profile.time_of_birth) {
    bits.push(profile.time_of_birth);
  }

  if (profile.place_of_birth) {
    bits.push(profile.place_of_birth);
  } else if (profile.timezone) {
    bits.push(profile.timezone);
  }

  return bits.join(' · ');
}

type Action = { id: number; kind: 'edit' | 'delete' } | null;

/** Every profile the browser knows about, with editing for the ones it keeps. */
export function SavedProfileList() {
  const { profiles, sessionProfile } = useStore();
  const [action, setAction] = useState<Action>(null);

  const rows = [
    ...(sessionProfile ? [{ profile: sessionProfile, badge: 'Browser session' }] : []),
    ...profiles
      .filter((profile) => profile.id !== sessionProfile?.id)
      .map((profile) => ({
        profile,
        badge: profile.id < 0 ? 'Saved on device' : 'Cloud-backed',
      })),
  ];

  if (rows.length === 0) {
    return <p className="product-desk__note">No profiles yet.</p>;
  }

  return (
    <ul className="product-desk__list">
      {rows.map(({ profile, badge }) => {
        // Profiles with negative ids live in this browser; the rest in an account.
        const inBrowser = profile.id < 0;
        const current = action?.id === profile.id ? action.kind : null;

        return (
          <li key={profile.id} className="product-desk__list-item profile-row">
            <div className="profile-row__summary">
              <div>
                <strong>{profile.name}</strong>
                <span className="product-desk__meta">{formatProfileMeta(profile)}</span>
              </div>
              <span className="product-desk__badge">{badge}</span>
            </div>

            {!inBrowser && (
              <span className="product-desk__meta">
                Account profiles cannot be edited or deleted here yet. Email support for changes.
              </span>
            )}

            {inBrowser && !current && (
              <div className="profile-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  aria-label={`Edit ${profile.name}`}
                  onClick={() => setAction({ id: profile.id, kind: 'edit' })}
                >
                  Edit
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  aria-label={`Delete ${profile.name}`}
                  onClick={() => setAction({ id: profile.id, kind: 'delete' })}
                >
                  Delete
                </button>
              </div>
            )}

            {current === 'edit' && (
              <ProfileEditForm
                profile={profile}
                onCancel={() => setAction(null)}
                onSave={(next) => {
                  updateBrowserProfile(profile, next);
                  setAction(null);
                }}
              />
            )}

            {current === 'delete' && (
              <div className="profile-confirm" role="alertdialog" aria-label="Confirm deletion">
                <p>
                  Delete {profile.name}? Its readings and journal entries kept in this browser are
                  removed too. This cannot be undone.
                </p>
                <div className="profile-actions">
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() => {
                      deleteBrowserProfile(profile);
                      setAction(null);
                    }}
                  >
                    Yes, delete
                  </button>
                  <button type="button" className="btn-secondary" onClick={() => setAction(null)}>
                    Keep it
                  </button>
                </div>
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}

export default SavedProfileList;
