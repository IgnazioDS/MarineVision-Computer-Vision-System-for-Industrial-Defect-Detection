import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';

interface LayoutProps {
  children: React.ReactNode;
}

const layoutStyles = `
  .layout {
    display: flex;
    height: 100vh;
    background-color: var(--bg-primary);
  }

  .sidebar {
    width: 250px;
    background-color: var(--bg-panel);
    border-right: 1px solid var(--border-color);
    display: flex;
    flex-direction: column;
    padding: var(--spacing-lg);
    overflow-y: auto;
  }

  .sidebar-logo {
    display: flex;
    align-items: center;
    gap: var(--spacing-md);
    margin-bottom: var(--spacing-2xl);
    padding-bottom: var(--spacing-lg);
    border-bottom: 1px solid var(--border-color);
  }

  .sidebar-logo-icon {
    font-size: 1.75rem;
  }

  .sidebar-logo-text {
    font-size: var(--font-size-lg);
    font-weight: 700;
    color: var(--text-primary);
  }

  .sidebar-nav {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
  }

  .sidebar-nav-item {
    display: flex;
    align-items: center;
    gap: var(--spacing-md);
    padding: var(--spacing-md) var(--spacing-lg);
    color: var(--text-muted);
    text-decoration: none;
    border-radius: var(--border-radius-md);
    transition: all var(--transition-duration) var(--transition-easing);
    font-weight: 500;
    font-size: var(--font-size-sm);
  }

  .sidebar-nav-item:hover {
    background-color: rgba(34, 184, 207, 0.1);
    color: var(--text-primary);
  }

  .sidebar-nav-item.active {
    background-color: rgba(34, 184, 207, 0.2);
    color: var(--accent);
    border-left: 3px solid var(--accent);
    padding-left: calc(var(--spacing-lg) - 3px);
  }

  .sidebar-nav-icon {
    font-size: 1.25rem;
    width: 20px;
  }

  .sidebar-footer {
    padding-top: var(--spacing-lg);
    border-top: 1px solid var(--border-color);
    color: var(--text-muted);
    font-size: var(--font-size-xs);
    text-align: center;
  }

  .main-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .header {
    background-color: var(--bg-panel);
    border-bottom: 1px solid var(--border-color);
    padding: var(--spacing-lg);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .header-title {
    font-size: var(--font-size-xl);
    font-weight: 600;
    color: var(--text-primary);
  }

  .header-actions {
    display: flex;
    gap: var(--spacing-md);
  }

  .page-content {
    flex: 1;
    overflow-y: auto;
    padding: var(--spacing-lg);
  }

  @media (max-width: 768px) {
    .layout {
      flex-direction: column;
    }

    .sidebar {
      width: 100%;
      padding: var(--spacing-md);
    }

    .sidebar-nav {
      flex-direction: row;
      flex-wrap: wrap;
    }

    .sidebar-nav-item {
      flex: 1;
      min-width: 120px;
      padding: var(--spacing-sm) var(--spacing-md);
      gap: var(--spacing-sm);
    }
  }
`;

export const Layout: React.FC<LayoutProps> = ({ children }) => {
  const location = useLocation();

  const navItems = [
    { path: '/', label: 'Dashboard', icon: '📊' },
    { path: '/inspections', label: 'Inspections', icon: '🔍' },
    { path: '/inspections/new', label: 'New Inspection', icon: '➕' },
    { path: '/assets', label: 'Assets', icon: '🏭' },
    { path: '/reports', label: 'Reports', icon: '📄' },
  ];

  const isActive = (path: string) => {
    if (path === '/' && location.pathname === '/') return true;
    if (path !== '/' && location.pathname.startsWith(path)) return true;
    return false;
  };

  return (
    <>
      <style>{layoutStyles}</style>
      <div className="layout">
        <aside className="sidebar">
          <div className="sidebar-logo">
            <span className="sidebar-logo-icon">🌊</span>
            <span className="sidebar-logo-text">MarineVision</span>
          </div>

          <nav className="sidebar-nav">
            {navItems.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className={`sidebar-nav-item ${isActive(item.path) ? 'active' : ''}`}
              >
                <span className="sidebar-nav-icon">{item.icon}</span>
                <span>{item.label}</span>
              </Link>
            ))}
          </nav>

          <div className="sidebar-footer">
            <p style={{ margin: 0 }}>v1.0.0</p>
          </div>
        </aside>

        <div className="main-content">
          <div className="page-content">{children}</div>
        </div>
      </div>
    </>
  );
};
