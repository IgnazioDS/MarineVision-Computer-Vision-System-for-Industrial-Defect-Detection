import React from 'react';
import { InspectionStatus } from '../types';

interface StatusBadgeProps {
  status: InspectionStatus;
}

const statusStyles = `
  .status-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: var(--border-radius-md);
    font-size: var(--font-size-xs);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    white-space: nowrap;
  }

  .status-badge.pending {
    background-color: rgba(139, 152, 165, 0.15);
    color: var(--text-muted);
    border: 1px solid rgba(139, 152, 165, 0.3);
  }

  .status-badge.processing {
    background-color: rgba(34, 184, 207, 0.15);
    color: var(--accent);
    border: 1px solid rgba(34, 184, 207, 0.3);
  }

  .status-badge.completed {
    background-color: rgba(70, 167, 88, 0.15);
    color: #46A758;
    border: 1px solid rgba(70, 167, 88, 0.3);
  }

  .status-badge.failed {
    background-color: rgba(229, 72, 77, 0.15);
    color: #E5484D;
    border: 1px solid rgba(229, 72, 77, 0.3);
  }
`;

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  return (
    <>
      <style>{statusStyles}</style>
      <span className={`status-badge ${status}`}>{status}</span>
    </>
  );
};
