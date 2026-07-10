import React from 'react';

interface ConfirmDialogProps {
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  isDestructive?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

const confirmDialogStyles = `
  .confirm-dialog-backdrop {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(0, 0, 0, 0.5);
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 1000;
  }

  .confirm-dialog {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-2xl);
    max-width: 400px;
    width: 90%;
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
    animation: slideUp 200ms ease-in-out;
  }

  .confirm-dialog-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-md) 0;
  }

  .confirm-dialog-message {
    color: var(--text-muted);
    font-size: var(--font-size-sm);
    margin: 0 0 var(--spacing-lg) 0;
    line-height: 1.6;
  }

  .confirm-dialog-actions {
    display: flex;
    gap: var(--spacing-md);
    justify-content: flex-end;
  }

  .confirm-dialog-button {
    padding: 0.5rem 1.25rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    font-size: var(--font-size-sm);
    border: 1px solid var(--border-color);
    cursor: pointer;
    transition: all var(--transition-duration) var(--transition-easing);
  }

  .confirm-dialog-button.cancel {
    background-color: var(--bg-panel);
    color: var(--text-primary);
  }

  .confirm-dialog-button.cancel:hover {
    border-color: var(--accent);
    background-color: rgba(34, 184, 207, 0.1);
  }

  .confirm-dialog-button.confirm {
    background-color: var(--accent);
    color: var(--bg-primary);
    border-color: var(--accent);
  }

  .confirm-dialog-button.confirm:hover {
    opacity: 0.9;
  }

  .confirm-dialog-button.destructive {
    background-color: #E5484D;
    border-color: #E5484D;
    color: white;
  }

  .confirm-dialog-button.destructive:hover {
    opacity: 0.9;
  }

  @keyframes slideUp {
    from {
      opacity: 0;
      transform: translateY(20px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }
`;

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  isDestructive = false,
  onConfirm,
  onCancel,
}) => {
  return (
    <>
      <style>{confirmDialogStyles}</style>
      <div className="confirm-dialog-backdrop" onClick={onCancel}>
        <div className="confirm-dialog" onClick={(e) => e.stopPropagation()}>
          <h2 className="confirm-dialog-title">{title}</h2>
          <p className="confirm-dialog-message">{message}</p>
          <div className="confirm-dialog-actions">
            <button className="confirm-dialog-button cancel" onClick={onCancel}>
              {cancelLabel}
            </button>
            <button
              className={`confirm-dialog-button confirm ${isDestructive ? 'destructive' : ''}`}
              onClick={onConfirm}
            >
              {confirmLabel}
            </button>
          </div>
        </div>
      </div>
    </>
  );
};
