import React from 'react';

interface StatCardProps {
  title: string;
  value: number | string;
  icon?: string;
  trend?: {
    direction: 'up' | 'down';
    value: number;
  };
  color?: 'critical' | 'high' | 'medium' | 'low' | 'default';
}

const statCardStyles = `
  .stat-card {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
    display: flex;
    flex-direction: column;
    gap: var(--spacing-md);
    transition: all var(--transition-duration) var(--transition-easing);
  }

  .stat-card:hover {
    border-color: var(--accent);
    box-shadow: 0 0 0 1px rgba(34, 184, 207, 0.1);
  }

  .stat-card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
  }

  .stat-card-title {
    color: var(--text-muted);
    font-size: var(--font-size-sm);
    font-weight: 500;
    margin: 0;
  }

  .stat-card-icon {
    font-size: 1.5rem;
  }

  .stat-card-value {
    font-size: 2rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0;
  }

  .stat-card-trend {
    display: flex;
    align-items: center;
    gap: 0.25rem;
    font-size: var(--font-size-sm);
    font-weight: 500;
  }

  .stat-card-trend.up {
    color: #46A758;
  }

  .stat-card-trend.down {
    color: #E5484D;
  }
`;

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  icon,
  trend,
  color = 'default',
}) => {
  return (
    <>
      <style>{statCardStyles}</style>
      <div className="stat-card">
        <div className="stat-card-header">
          <h3 className="stat-card-title">{title}</h3>
          {icon && <span className="stat-card-icon">{icon}</span>}
        </div>
        <p className="stat-card-value">{value}</p>
        {trend && (
          <div className={`stat-card-trend ${trend.direction}`}>
            <span>{trend.direction === 'up' ? '↑' : '↓'}</span>
            <span>{trend.value}%</span>
          </div>
        )}
      </div>
    </>
  );
};
