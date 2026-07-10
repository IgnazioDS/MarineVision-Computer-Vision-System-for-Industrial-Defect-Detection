import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { StatCard, Spinner, ErrorBanner } from '../components';
import { getStats, listInspections } from '../api/endpoints';
import { StatsOverview, Inspection, ApiError } from '../types';

const dashboardStyles = `
  .dashboard {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: var(--spacing-lg);
  }

  .charts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
    gap: var(--spacing-lg);
  }

  .chart-card {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
  }

  .chart-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-md) 0;
  }

  .recent-inspections {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
  }

  .recent-inspections-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: var(--spacing-lg);
  }

  .recent-inspections-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0;
  }

  .recent-inspections-link {
    color: var(--accent);
    text-decoration: none;
    font-size: var(--font-size-sm);
    font-weight: 500;
  }

  .inspection-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: var(--spacing-md) 0;
    border-bottom: 1px solid var(--border-color);
  }

  .inspection-row:last-child {
    border-bottom: none;
  }

  .inspection-info {
    flex: 1;
  }

  .inspection-title {
    font-weight: 500;
    color: var(--text-primary);
    margin: 0 0 0.25rem 0;
  }

  .inspection-meta {
    font-size: var(--font-size-xs);
    color: var(--text-muted);
    margin: 0;
  }

  @media (max-width: 768px) {
    .stats-grid {
      grid-template-columns: repeat(2, 1fr);
    }

    .charts-grid {
      grid-template-columns: 1fr;
    }
  }
`;

const severityColors = {
  critical: '#E5484D',
  high: '#F76B15',
  medium: '#FFC53D',
  low: '#46A758',
};

export const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<StatsOverview | null>(null);
  const [recentInspections, setRecentInspections] = useState<Inspection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        setError(null);

        const statsRes = await getStats();
        setStats(statsRes.data);

        const inspectionsRes = await listInspections({
          page: 1,
          pageSize: 5,
        });
        setRecentInspections(inspectionsRes.data);
      } catch (err) {
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError('Failed to load dashboard');
        }
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) {
    return <Spinner label="Loading dashboard..." />;
  }

  if (!stats) {
    return <ErrorBanner message={error || 'Failed to load stats'} />;
  }

  const severityData = [
    { name: 'Critical', value: stats.detections_by_severity.critical, fill: severityColors.critical },
    { name: 'High', value: stats.detections_by_severity.high, fill: severityColors.high },
    { name: 'Medium', value: stats.detections_by_severity.medium, fill: severityColors.medium },
    { name: 'Low', value: stats.detections_by_severity.low, fill: severityColors.low },
  ].filter((item) => item.value > 0);

  return (
    <>
      <style>{dashboardStyles}</style>
      <div className="dashboard">
        <h1>Dashboard</h1>

        <div className="stats-grid">
          <StatCard title="Total Assets" value={stats.assets_total} icon="🏭" />
          <StatCard title="Total Inspections" value={stats.inspections_total} icon="🔍" />
          <StatCard title="Total Detections" value={stats.detections_total} icon="⚠️" />
          <StatCard
            title="Critical Issues"
            value={stats.detections_by_severity.critical}
            color="critical"
            icon="🚨"
          />
        </div>

        <div className="charts-grid">
          {severityData.length > 0 && (
            <div className="chart-card">
              <h3 className="chart-title">Detections by Severity</h3>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={severityData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, value }) => `${name}: ${value}`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {severityData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.fill} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}

          {stats.inspections_per_day.length > 0 && (
            <div className="chart-card">
              <h3 className="chart-title">Inspections per Day (Last 14 Days)</h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart
                  data={stats.inspections_per_day}
                  margin={{ top: 20, right: 30, left: 0, bottom: 0 }}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="var(--border-color)"
                    opacity={0.5}
                  />
                  <XAxis
                    dataKey="date"
                    stroke="var(--text-muted)"
                    style={{ fontSize: '12px' }}
                  />
                  <YAxis stroke="var(--text-muted)" style={{ fontSize: '12px' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-panel)',
                      border: `1px solid var(--border-color)`,
                      borderRadius: 'var(--border-radius-md)',
                      color: 'var(--text-primary)',
                    }}
                  />
                  <Bar dataKey="count" fill={severityColors.medium} name="Inspections" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {recentInspections.length > 0 && (
          <div className="recent-inspections">
            <div className="recent-inspections-header">
              <h3 className="recent-inspections-title">Recent Inspections</h3>
              <Link to="/inspections" className="recent-inspections-link">
                View All →
              </Link>
            </div>
            {recentInspections.map((inspection) => (
              <Link
                key={inspection.id}
                to={`/inspections/${inspection.id}`}
                style={{ textDecoration: 'none' }}
              >
                <div className="inspection-row">
                  <div className="inspection-info">
                    <p className="inspection-title">{inspection.title}</p>
                    <p className="inspection-meta">
                      {new Date(inspection.created_at).toLocaleDateString()} • Status:{' '}
                      {inspection.status}
                    </p>
                  </div>
                  <span style={{ fontSize: '1.5rem' }}>→</span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </>
  );
};
