import React from 'react';

interface ErrorBannerProps {
  message: string;
  onDismiss?: () => void;
}

const errorBannerStyles = `
  .error-banner {
    background-color: rgba(229, 72, 77, 0.15);
    border: 1px solid rgba(229, 72, 77, 0.3);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: var(--spacing-md);
  }

  .error-banner-content {
    flex: 1;
    display: flex;
    gap: var(--spacing-md);
  }

  .error-banner-icon {
    color: #E5484D;
    font-weight: 700;
    flex-shrink: 0;
  }

  .error-banner-message {
    color: #E5484D;
    font-size: var(--font-size-sm);
    margin: 0;
  }

  .error-banner-close {
    background: none;
    border: none;
    color: #E5484D;
    cursor: pointer;
    padding: 0;
    font-size: 1.25rem;
    flex-shrink: 0;
    transition: opacity var(--transition-duration) var(--transition-easing);
  }

  .error-banner-close:hover {
    opacity: 0.7;
  }
`;

export const ErrorBanner: React.FC<ErrorBannerProps> = ({ message, onDismiss }) => {
  return (
    <>
      <style>{errorBannerStyles}</style>
      <div className="error-banner" role="alert">
        <div className="error-banner-content">
          <span className="error-banner-icon">⚠</span>
          <p className="error-banner-message">{message}</p>
        </div>
        {onDismiss && (
          <button className="error-banner-close" onClick={onDismiss} aria-label="Dismiss error">
            ✕
          </button>
        )}
      </div>
    </>
  );
};
