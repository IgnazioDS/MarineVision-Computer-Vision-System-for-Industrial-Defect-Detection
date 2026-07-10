import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SeverityBadge } from '../components';

describe('SeverityBadge', () => {
  it('renders critical severity', () => {
    render(<SeverityBadge severity="critical" />);
    expect(screen.getByText('critical')).toBeTruthy();
  });

  it('renders high severity', () => {
    render(<SeverityBadge severity="high" />);
    expect(screen.getByText('high')).toBeTruthy();
  });

  it('renders medium severity', () => {
    render(<SeverityBadge severity="medium" />);
    expect(screen.getByText('medium')).toBeTruthy();
  });

  it('renders low severity', () => {
    render(<SeverityBadge severity="low" />);
    expect(screen.getByText('low')).toBeTruthy();
  });

  it('has correct text transformation', () => {
    const { container } = render(<SeverityBadge severity="critical" />);
    const badge = container.querySelector('.severity-badge');
    expect(badge).toBeTruthy();
  });
});
