import React from 'react';

interface SpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  label?: string;
}

const spinnerStyles = `
  .spinner-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--spacing-md);
  }

  .spinner {
    border: 3px solid rgba(139, 152, 165, 0.2);
    border-top: 3px solid var(--accent);
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }

  .spinner.sm {
    width: 24px;
    height: 24px;
  }

  .spinner.md {
    width: 36px;
    height: 36px;
  }

  .spinner.lg {
    width: 48px;
    height: 48px;
  }

  .spinner-label {
    font-size: var(--font-size-sm);
    color: var(--text-muted);
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
`;

export const Spinner: React.FC<SpinnerProps> = ({ size = 'md', label = 'Loading' }) => {
  return (
    <>
      <style>{spinnerStyles}</style>
      <div className="spinner-container">
        <div className={`spinner ${size}`} />
        {label && <p className="spinner-label">{label}</p>}
      </div>
    </>
  );
};
