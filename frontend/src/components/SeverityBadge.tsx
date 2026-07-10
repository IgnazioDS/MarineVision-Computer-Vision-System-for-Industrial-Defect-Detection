import React from 'react';
import { Severity } from '../types';

interface SeverityBadgeProps {
  severity: Severity;
}

const severityStyles = `
  .severity-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: var(--border-radius-md);
    font-size: var(--font-size-xs);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    white-space: nowrap;
  }

  .severity-badge.critical {
    background-color: rgba(229, 72, 77, 0.15);
    color: #E5484D;
    border: 1px solid rgba(229, 72, 77, 0.3);
  }

  .severity-badge.high {
    background-color: rgba(247, 107, 21, 0.15);
    color: #F76B15;
    border: 1px solid rgba(247, 107, 21, 0.3);
  }

  .severity-badge.medium {
    background-color: rgba(255, 197, 61, 0.15);
    color: #FFC53D;
    border: 1px solid rgba(255, 197, 61, 0.3);
  }

  .severity-badge.low {
    background-color: rgba(70, 167, 88, 0.15);
    color: #46A758;
    border: 1px solid rgba(70, 167, 88, 0.3);
  }
`;

export const SeverityBadge: React.FC<SeverityBadgeProps> = ({ severity }) => {
  return (
    <>
      <style>{severityStyles}</style>
      <span className={`severity-badge ${severity}`}>{severity}</span>
    </>
  );
};
