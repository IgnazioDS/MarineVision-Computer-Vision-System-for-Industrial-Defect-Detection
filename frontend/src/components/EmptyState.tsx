import React from 'react';

interface EmptyStateProps {
  title: string;
  description?: string;
  icon?: string;
  action?: {
    label: string;
    onClick: () => void;
  };
}

const emptyStateStyles = `
  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--spacing-lg);
    padding: var(--spacing-2xl);
    text-align: center;
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    min-height: 300px;
  }

  .empty-state-icon {
    font-size: 3rem;
    opacity: 0.5;
  }

  .empty-state-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0;
  }

  .empty-state-description {
    color: var(--text-muted);
    font-size: var(--font-size-sm);
    margin: 0;
    max-width: 400px;
  }

  .empty-state-action {
    background-color: var(--accent);
    color: var(--bg-primary);
    padding: 0.5rem 1.25rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    transition: opacity var(--transition-duration) var(--transition-easing);
  }

  .empty-state-action:hover {
    opacity: 0.9;
  }
`;

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  icon = '📭',
  action,
}) => {
  return (
    <>
      <style>{emptyStateStyles}</style>
      <div className="empty-state">
        <div className="empty-state-icon">{icon}</div>
        <h3 className="empty-state-title">{title}</h3>
        {description && <p className="empty-state-description">{description}</p>}
        {action && (
          <button className="empty-state-action" onClick={action.onClick}>
            {action.label}
          </button>
        )}
      </div>
    </>
  );
};
