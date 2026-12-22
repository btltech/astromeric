import { useState } from 'react';

export function useBirthDate(initial = '') {
  const [year = '', month = '', day = ''] = initial.split('-');
  const [parts, setParts] = useState({ day, month, year });
  const iso = [parts.year, parts.month.padStart(2, '0'), parts.day.padStart(2, '0')].join('-');
  // A UTC round trip rejects dates like 31 April without shifting the birthday by timezone.
  const date = new Date(iso + 'T00:00:00Z');
  const valid =
    parts.year.length === 4 &&
    parts.year !== '0000' &&
    Number.isFinite(date.getTime()) &&
    date.toISOString().slice(0, 10) === iso;
  return {
    parts,
    setParts,
    value: valid ? iso : '',
    empty: !parts.day && !parts.month && !parts.year,
  };
}

const fields = [
  ['day', 'Day', 'DD'],
  ['month', 'Month', 'MM'],
  ['year', 'Year', 'YYYY'],
] as const;

export function BirthDateFields({
  date,
  onEnter,
  onEdit,
}: {
  date: ReturnType<typeof useBirthDate>;
  onEnter?: () => void;
  onEdit: () => void;
}) {
  return (
    <fieldset style={{ border: 0, padding: 0, margin: 0, minWidth: 0, width: '100%' }}>
      <legend style={{ padding: 0, marginBottom: '0.5rem' }}>Birth date</legend>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1.4fr', gap: '0.5rem' }}>
        {fields.map(([key, label, placeholder]) => (
          <label key={key} style={{ minWidth: 0 }}>
            {label}
            <input
              type="text"
              inputMode="numeric"
              placeholder={placeholder}
              maxLength={placeholder.length}
              style={{
                width: '100%',
                minWidth: 0,
                boxSizing: 'border-box',
                paddingInline: '0.5rem',
                fontSize: '16px',
              }}
              value={date.parts[key]}
              onChange={(event) => {
                const digits = event.target.value.replace(/\D/g, '');
                date.setParts((current) => ({ ...current, [key]: digits }));
                onEdit();
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && onEnter) {
                  event.preventDefault();
                  onEnter();
                }
              }}
            />
          </label>
        ))}
      </div>
    </fieldset>
  );
}
