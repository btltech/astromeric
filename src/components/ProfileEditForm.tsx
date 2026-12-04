import React, { useState } from 'react';
import type { SavedProfile } from '../types';
import { LocationAutocomplete } from './LocationAutocomplete';

interface Props {
  profile: SavedProfile;
  onSave: (next: SavedProfile) => void;
  onCancel: () => void;
}

type Place = Pick<SavedProfile, 'place_of_birth' | 'latitude' | 'longitude' | 'timezone'>;

const NO_PLACE: Place = {
  place_of_birth: null,
  latitude: null,
  longitude: null,
  timezone: null,
};

export function ProfileEditForm({ profile, onSave, onCancel }: Props) {
  const [name, setName] = useState(profile.name);
  const [dateOfBirth, setDateOfBirth] = useState(profile.date_of_birth);
  const [timeOfBirth, setTimeOfBirth] = useState(profile.time_of_birth ?? '');
  const [place, setPlace] = useState<Place>({
    place_of_birth: profile.place_of_birth,
    latitude: profile.latitude,
    longitude: profile.longitude,
    timezone: profile.timezone,
  });
  const [searching, setSearching] = useState(false);
  const [typed, setTyped] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return setError('Enter a name.');
    if (!dateOfBirth) return setError('Enter a birth date.');
    if (searching && typed.trim()) {
      return setError('Choose a birthplace from the search results, or cancel the search.');
    }
    onSave({
      ...profile,
      ...place,
      name: name.trim(),
      date_of_birth: dateOfBirth,
      time_of_birth: timeOfBirth || null,
    });
  };

  const stopSearching = () => {
    setSearching(false);
    setTyped('');
    setError('');
  };

  const hasPlace = Boolean(place.place_of_birth || place.timezone);

  return (
    <form className="profile-edit" onSubmit={handleSubmit} aria-label={`Edit ${profile.name}`}>
      <label>
        <span>Name</span>
        <input value={name} maxLength={100} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>
        <span>Birth date</span>
        <input type="date" value={dateOfBirth} onChange={(e) => setDateOfBirth(e.target.value)} />
      </label>
      <label>
        <span>Birth time (leave empty if unknown)</span>
        <input type="time" value={timeOfBirth} onChange={(e) => setTimeOfBirth(e.target.value)} />
      </label>

      <div className="profile-edit__place">
        <span>Birthplace</span>
        {searching ? (
          <>
            <LocationAutocomplete
              placeholder="Search for a city"
              onQueryChange={setTyped}
              onSelect={(location) => {
                setPlace({
                  place_of_birth: location.name,
                  latitude: location.latitude,
                  longitude: location.longitude,
                  timezone: location.timezone,
                });
                stopSearching();
              }}
            />
            <button type="button" className="btn-secondary" onClick={stopSearching}>
              Cancel search
            </button>
          </>
        ) : (
          <>
            <p>
              {hasPlace
                ? [place.place_of_birth, place.timezone].filter(Boolean).join(' · ')
                : 'Not added'}
            </p>
            <div className="profile-actions">
              <button type="button" className="btn-secondary" onClick={() => setSearching(true)}>
                {hasPlace ? 'Change birthplace' : 'Add birthplace'}
              </button>
              {hasPlace && (
                <button type="button" className="btn-secondary" onClick={() => setPlace(NO_PLACE)}>
                  Remove birthplace
                </button>
              )}
            </div>
          </>
        )}
      </div>

      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}

      <div className="profile-actions">
        <button type="submit" className="btn-primary">
          Save changes
        </button>
        <button type="button" className="btn-secondary" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}

export default ProfileEditForm;
