import { useState } from 'react';
import { useTranslation } from 'react-i18next';

// Today where the person is, as YYYY-MM-DD, so it compares directly with the typed date.
function todayIso() {
  const now = new Date();
  const pad = (part: number) => String(part).padStart(2, '0');
  return [now.getFullYear(), pad(now.getMonth() + 1), pad(now.getDate())].join('-');
}

export function useBirthDate(initial = '') {
  const [year = '', month = '', day = ''] = initial.split('-');
  const [parts, setParts] = useState({ day, month, year });
  const iso = [parts.year, parts.month.padStart(2, '0'), parts.day.padStart(2, '0')].join('-');
  // A UTC round trip rejects dates like 31 April without shifting the birthday by timezone.
  const date = new Date(iso + 'T00:00:00Z');
  const real =
    parts.year.length === 4 &&
    parts.year !== '0000' &&
    Number.isFinite(date.getTime()) &&
    date.toISOString().slice(0, 10) === iso;
  // Translation key for what is wrong with the date, or '' when it can be used.
  let errorKey = '';
  if (!parts.day && !parts.month && !parts.year) errorKey = 'form.errors.dobRequired';
  else if (!real) errorKey = 'form.errors.dobInvalid';
  else if (iso > todayIso()) errorKey = 'form.errors.dobFuture';
  return { parts, setParts, value: errorKey ? '' : iso, errorKey };
}

const fields = [
  ['day', 'form.birthDay', 'DD'],
  ['month', 'form.birthMonth', 'MM'],
  ['year', 'form.birthYear', 'YYYY'],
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
  const { t } = useTranslation();
  return (
    <fieldset style={{ border: 0, padding: 0, margin: 0, minWidth: 0, width: '100%' }}>
      <legend style={{ padding: 0, marginBottom: '0.5rem' }}>{t('form.dateOfBirth')}</legend>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1.4fr', gap: '0.5rem' }}>
        {fields.map(([key, labelKey, placeholder]) => (
          <label
            key={key}
            // Sized to fit the narrow columns on a phone, where "MONTH" ran into "YEAR".
            style={{ minWidth: 0, fontSize: '0.75rem', letterSpacing: 0, textTransform: 'none' }}
          >
            {t(labelKey)}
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
