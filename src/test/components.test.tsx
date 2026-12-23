import { ProfileEditForm } from '../components/ProfileEditForm';
import en from '../i18n/locales/en.json';
import es from '../i18n/locales/es.json';
import fr from '../i18n/locales/fr.json';
import ne from '../i18n/locales/ne.json';
import ro from '../i18n/locales/ro.json';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';

// ============================================
// FortuneForm Tests
// ============================================
import { FortuneForm } from '../components/FortuneForm';

// Mock LocationAutocomplete since it has external dependencies
vi.mock('../components/LocationAutocomplete', () => ({
  LocationAutocomplete: ({
    onSelect,
    placeholder,
  }: {
    onSelect: (loc: unknown) => void;
    placeholder: string;
  }) => (
    <input
      data-testid="location-autocomplete"
      placeholder={placeholder}
      onChange={(e) => {
        if (e.target.value === 'New York') {
          onSelect({
            name: 'New York, NY, USA',
            latitude: 40.7128,
            longitude: -74.006,
            timezone: 'America/New_York',
          });
        }
      }}
    />
  ),
}));

describe('FortuneForm', () => {
  const mockOnSubmit = vi.fn();

  const enterDate = async (iso: string) => {
    const [year, month, day] = iso.split('-');
    fireEvent.change(await screen.findByLabelText('form.birthDay'), { target: { value: day } });
    fireEvent.change(screen.getByLabelText('form.birthMonth'), { target: { value: month } });
    fireEvent.change(screen.getByLabelText('form.birthYear'), { target: { value: year } });
  };

  const getTimeInput = async (container: HTMLElement) => {
    await waitFor(() => {
      expect(container.querySelector('input[type="time"]')).toBeInTheDocument();
    });

    return container.querySelector('input[type="time"]') as HTMLInputElement;
  };

  const getLocationInput = async () => {
    await waitFor(() => {
      expect(screen.getByTestId('location-autocomplete')).toBeInTheDocument();
    });

    return screen.getByTestId('location-autocomplete');
  };

  beforeEach(() => {
    mockOnSubmit.mockClear();
  });

  it('renders all form fields across steps', async () => {
    const { container } = render(<FortuneForm onSubmit={mockOnSubmit} isLoading={false} />);
    const user = userEvent.setup();

    // Step 1: Name
    expect(screen.getByText(/What is your name/i)).toBeInTheDocument();
    await user.type(screen.getByPlaceholderText(/form\.fullNamePlaceholder/i), 'John Doe');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 2: DOB
    expect(await screen.findByText(/When were you born/i)).toBeInTheDocument();
    const timeInput = await getTimeInput(container);

    await user.type(timeInput!, '14:30');
    await enterDate('1990-05-15');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 3: Location
    expect(await screen.findByText(/Where were you born/i)).toBeInTheDocument();
    const locationInput = await getLocationInput();
    await user.type(locationInput, 'New York');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 4: Summary
    expect(await screen.findByText(/Ready for your destiny/i)).toBeInTheDocument();
    expect(await screen.findByText('John Doe')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /prediction/i })).toBeInTheDocument();
  });

  it('shows validation error when name is empty', async () => {
    render(<FortuneForm onSubmit={mockOnSubmit} isLoading={false} />);
    const user = userEvent.setup();

    // Try to go to next step without name
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Expect error message (translated key usually)
    expect(await screen.findByText(/form\.errors\.nameRequired/i)).toBeInTheDocument();
    expect(mockOnSubmit).not.toHaveBeenCalled();
  });

  it('shows validation error when date is empty on step 2', async () => {
    render(<FortuneForm onSubmit={mockOnSubmit} isLoading={false} />);
    const user = userEvent.setup();

    // Step 1
    await user.type(screen.getByPlaceholderText(/form\.fullNamePlaceholder/i), 'John Doe');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 2
    expect(await screen.findByText(/When were you born/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /next/i }));

    expect(await screen.findByText(/form\.errors\.dobRequired/i)).toBeInTheDocument();
  });

  it('requires a confirmed location selection on step 3', async () => {
    render(<FortuneForm onSubmit={mockOnSubmit} isLoading={false} />);
    const user = userEvent.setup();

    await user.type(screen.getByPlaceholderText(/form\.fullNamePlaceholder/i), 'John Doe');
    await user.click(screen.getByRole('button', { name: /next/i }));

    await enterDate('1990-05-15');
    await user.click(screen.getByRole('button', { name: /next/i }));

    expect(await screen.findByText(/Where were you born/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /next/i }));

    expect(
      await screen.findByText(/Choose a birth place from the search results before continuing\./i)
    ).toBeInTheDocument();
    expect(screen.queryByText(/Ready for your destiny/i)).not.toBeInTheDocument();
  });

  it('submits a 1959 birthday without navigating a calendar', async () => {
    const { container } = render(<FortuneForm onSubmit={mockOnSubmit} isLoading={false} />);
    const user = userEvent.setup();

    // Step 1
    await user.type(screen.getByPlaceholderText(/form\.fullNamePlaceholder/i), 'Jane Doe');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 2
    expect(await screen.findByText(/When were you born/i)).toBeInTheDocument();
    const timeInput = await getTimeInput(container);
    await enterDate('1959-12-22');
    await user.type(timeInput!, '14:30');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 3
    const locationInput = await screen.findByTestId('location-autocomplete');
    await user.type(locationInput, 'New York');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 4
    const submitButton = await screen.findByRole('button', { name: /prediction/i });
    await user.click(submitButton);

    expect(mockOnSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        name: 'Jane Doe',
        date_of_birth: '1959-12-22',
        time_of_birth: '14:30',
        place_of_birth: 'New York, NY, USA',
      })
    );
  });

  it('disables submit button when loading', async () => {
    render(<FortuneForm onSubmit={mockOnSubmit} isLoading={true} />);
    const user = userEvent.setup();

    // Go to last step
    await user.type(screen.getByPlaceholderText(/form\.fullNamePlaceholder/i), 'John');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Wait for step 2
    expect(await screen.findByText(/When were you born/i)).toBeInTheDocument();
    await enterDate('1990-01-01');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Wait for step 3
    expect(await screen.findByText(/Where were you born/i)).toBeInTheDocument();
    await user.type(await screen.findByTestId('location-autocomplete'), 'New York');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Wait for step 4
    expect(await screen.findByText(/Ready for your destiny/i)).toBeInTheDocument();
    const submitButton = await screen.findByRole('button', { name: /form\.readingStars/i });
    expect(submitButton).toBeDisabled();
  });

  it('updates location when LocationAutocomplete selects a place', async () => {
    render(<FortuneForm onSubmit={mockOnSubmit} isLoading={false} />);
    const user = userEvent.setup();

    // Step 1
    await user.type(screen.getByPlaceholderText(/form\.fullNamePlaceholder/i), 'John');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 2
    expect(await screen.findByText(/When were you born/i)).toBeInTheDocument();
    await enterDate('1990-01-01');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 3: Location
    expect(await screen.findByText(/Where were you born/i)).toBeInTheDocument();
    const locationInput = await screen.findByTestId('location-autocomplete');
    await user.type(locationInput, 'New York');

    // Check that geo indicator appears (mock returns America/New_York)
    expect(await screen.findByText(/America\/New_York/)).toBeInTheDocument();
  });
});

// ============================================
// ErrorBoundary Tests
// ============================================
import { ErrorBoundary } from '../components/ErrorBoundary';

// Component that throws an error
const ThrowError = ({ shouldThrow }: { shouldThrow: boolean }) => {
  if (shouldThrow) {
    throw new Error('Test error message');
  }
  return <div>No error</div>;
};

describe('ErrorBoundary', () => {
  // Suppress console.error for cleaner test output
  const originalError = console.error;
  beforeEach(() => {
    console.error = vi.fn();
  });
  afterEach(() => {
    console.error = originalError;
  });

  it('renders children when there is no error', () => {
    render(
      <ErrorBoundary>
        <div>Child content</div>
      </ErrorBoundary>
    );

    expect(screen.getByText('Child content')).toBeInTheDocument();
  });

  it('renders error UI when child throws', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /refresh/i })).toBeInTheDocument();
  });

  it('logs error to console', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(console.error).toHaveBeenCalled();
  });
});

// ============================================
// Toast System Tests
// ============================================
import { ToastContainer, type ToastItem } from '../components/Toast';

describe('Toast System', () => {
  beforeEach(() => {
    // Reset toast state between tests (clear any existing toasts)
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders toast container', () => {
    render(<ToastContainer toasts={[]} onDismiss={() => {}} />);
    expect(screen.getByLabelText('Notifications')).toBeInTheDocument();
  });

  it('displays a toast message', () => {
    const testToast: ToastItem = {
      id: 'test-1',
      message: 'Test notification',
      type: 'success',
    };

    render(<ToastContainer toasts={[testToast]} onDismiss={() => {}} />);
    expect(screen.getByText('Test notification')).toBeInTheDocument();
  });

  it('shows correct icon for each toast type', () => {
    const toasts: ToastItem[] = [
      { id: '1', message: 'Success', type: 'success' },
      { id: '2', message: 'Error', type: 'error' },
      { id: '3', message: 'Info', type: 'info' },
      { id: '4', message: 'Warning', type: 'warning' },
    ];

    render(<ToastContainer toasts={toasts} onDismiss={() => {}} />);

    // Check icons exist within toast-icon spans
    const iconSpans = document.querySelectorAll('.toast-icon');
    expect(iconSpans.length).toBe(4);

    const iconTexts = Array.from(iconSpans).map((el) => el.textContent);
    expect(iconTexts).toContain('✓');
    expect(iconTexts).toContain('✕');
    expect(iconTexts).toContain('ℹ');
    expect(iconTexts).toContain('⚠');
  });

  it('calls onDismiss when close button is clicked', async () => {
    const mockDismiss = vi.fn();
    const testToast: ToastItem = {
      id: 'test-1',
      message: 'Dismissable',
      type: 'info',
    };

    render(<ToastContainer toasts={[testToast]} onDismiss={mockDismiss} />);

    const closeButton = screen.getByLabelText('Dismiss notification');
    fireEvent.click(closeButton);

    expect(mockDismiss).toHaveBeenCalledWith('test-1');
  });

  it('has correct aria attributes for accessibility', () => {
    const testToast: ToastItem = {
      id: 'test-1',
      message: 'Accessible toast',
      type: 'success',
    };

    render(<ToastContainer toasts={[testToast]} onDismiss={() => {}} />);

    const toastElement = screen.getByRole('alert');
    expect(toastElement).toHaveAttribute('aria-live', 'polite');
  });
});

// ============================================
// Skeleton Component Tests
// ============================================
import { Skeleton, CardSkeleton, ProfileSkeleton } from '../components/Skeleton';

describe('Skeleton Components', () => {
  it('renders text skeleton with default height', () => {
    render(<Skeleton variant="text" />);
    const skeleton = document.querySelector('.skeleton');
    expect(skeleton).toBeInTheDocument();
  });

  it('renders circular skeleton', () => {
    render(<Skeleton variant="circular" width={64} height={64} />);
    const skeleton = document.querySelector('.skeleton');
    expect(skeleton).toHaveStyle({ borderRadius: '50%' });
  });

  it('renders multiple skeletons when count is specified', () => {
    render(<Skeleton variant="text" count={3} />);
    const skeletons = document.querySelectorAll('.skeleton');
    expect(skeletons.length).toBe(3);
  });

  it('renders CardSkeleton with proper structure', () => {
    render(<CardSkeleton />);
    const skeleton = document.querySelector('.card-skeleton');
    expect(skeleton).toBeInTheDocument();
  });

  it('renders ProfileSkeleton with avatar placeholder', () => {
    render(<ProfileSkeleton />);
    const skeletons = document.querySelectorAll('.skeleton');
    expect(skeletons.length).toBeGreaterThan(0);
  });
});

it('rejects impossible dates and preserves a saved birthday until edited', async () => {
  const onSave = vi.fn();
  render(
    <ProfileEditForm
      profile={{ id: 1, name: 'Test', date_of_birth: '1959-12-22' }}
      onSave={onSave}
      onCancel={vi.fn()}
    />
  );
  const user = userEvent.setup();
  const day = screen.getByLabelText('form.birthDay');
  expect(day).toHaveValue('22');
  expect(screen.getByLabelText('form.birthYear')).toHaveValue('1959');
  fireEvent.change(day, { target: { value: '29' } });
  fireEvent.change(screen.getByLabelText('form.birthMonth'), { target: { value: '2' } });
  await user.click(screen.getByText('Save changes'));
  expect(onSave).not.toHaveBeenCalled();
  expect(screen.getByRole('alert')).toHaveTextContent('form.errors.dobInvalid');
  fireEvent.change(screen.getByLabelText('form.birthYear'), { target: { value: '1960' } });
  await user.click(screen.getByText('Save changes'));
  expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ date_of_birth: '1960-02-29' }));
});

it('stops a future birth date before it can be saved', async () => {
  const onSave = vi.fn();
  render(
    <ProfileEditForm
      profile={{ id: 1, name: 'Test', date_of_birth: '1959-12-22' }}
      onSave={onSave}
      onCancel={vi.fn()}
    />
  );
  const user = userEvent.setup();
  const year = screen.getByLabelText('form.birthYear');
  fireEvent.change(year, { target: { value: String(new Date().getFullYear() + 1) } });
  await user.click(screen.getByText('Save changes'));
  expect(onSave).not.toHaveBeenCalled();
  expect(screen.getByRole('alert')).toHaveTextContent('form.errors.dobFuture');
  fireEvent.change(year, { target: { value: '1959' } });
  await user.click(screen.getByText('Save changes'));
  expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ date_of_birth: '1959-12-22' }));
});

it('has the birth date words in every language', () => {
  for (const [code, { form }] of Object.entries({ en, es, fr, ne, ro })) {
    const words = [form.dateOfBirth, form.birthDay, form.birthMonth, form.birthYear];
    words.push(form.errors.dobInvalid, form.errors.dobFuture, form.errors.dobRequired);
    expect(words.every(Boolean), code).toBe(true);
  }
});
