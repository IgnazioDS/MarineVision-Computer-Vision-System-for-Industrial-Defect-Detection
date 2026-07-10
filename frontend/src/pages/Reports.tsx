import React, { useEffect, useState } from 'react';
import { listReports, reportFileUrl } from '../api/endpoints';
import { Spinner, ErrorBanner, EmptyState, Pagination } from '../components';
import { Report, ApiError } from '../types';

const reportsStyles = `
  .reports-page {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .reports-title {
    font-size: var(--font-size-2xl);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0;
  }

  .reports-table {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    overflow: hidden;
  }

  .table-responsive {
    overflow-x: auto;
  }

  .download-btn {
    background-color: var(--accent);
    color: var(--bg-primary);
    padding: 0.25rem 0.75rem;
    border-radius: var(--border-radius-sm);
    font-weight: 600;
    border: none;
    cursor: pointer;
    font-size: var(--font-size-sm);
    transition: opacity var(--transition-duration) var(--transition-easing);
    text-decoration: none;
    display: inline-block;
  }

  .download-btn:hover {
    opacity: 0.9;
  }

  table {
    width: 100%;
    border-collapse: collapse;
  }

  th {
    background-color: rgba(34, 184, 207, 0.1);
    padding: var(--spacing-md);
    text-align: left;
    font-weight: 600;
    font-size: var(--font-size-sm);
    color: var(--text-primary);
  }

  td {
    padding: var(--spacing-md);
    border-bottom: 1px solid var(--border-color);
    font-size: var(--font-size-sm);
  }

  tr:hover {
    background-color: rgba(34, 184, 207, 0.05);
  }
`;

export const Reports: React.FC = () => {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    const fetchReports = async () => {
      try {
        setLoading(true);
        setError(null);
        const res = await listReports(page, pageSize);
        setReports(res.data);
        setTotal(res.meta?.total || 0);
      } catch (err) {
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError('Failed to load reports');
        }
      } finally {
        setLoading(false);
      }
    };

    fetchReports();
  }, [page]);

  if (loading && reports.length === 0) {
    return <Spinner label="Loading reports..." />;
  }

  return (
    <>
      <style>{reportsStyles}</style>
      <div className="reports-page">
        <h1 className="reports-title">Reports</h1>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        {reports.length === 0 ? (
          <EmptyState
            title="No reports found"
            description="Generate reports from completed inspections to download detailed analysis."
            icon="📋"
          />
        ) : (
          <>
            <div className="reports-table">
              <div className="table-responsive">
                <table>
                  <thead>
                    <tr>
                      <th>Report ID</th>
                      <th>Inspection ID</th>
                      <th>Format</th>
                      <th>Created</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reports.map((report) => (
                      <tr key={report.id}>
                        <td style={{ fontFamily: 'monospace', fontSize: 'var(--font-size-xs)' }}>
                          {report.id.substring(0, 8)}...
                        </td>
                        <td style={{ fontFamily: 'monospace', fontSize: 'var(--font-size-xs)' }}>
                          {report.inspection_id.substring(0, 8)}...
                        </td>
                        <td style={{ textTransform: 'uppercase', fontWeight: 600 }}>
                          {report.format}
                        </td>
                        <td style={{ color: 'var(--text-muted)' }}>
                          {new Date(report.created_at).toLocaleString()}
                        </td>
                        <td>
                          <a
                            href={reportFileUrl(report.id)}
                            download
                            className="download-btn"
                          >
                            ⬇ Download
                          </a>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {total > pageSize && (
              <div style={{ display: 'flex', justifyContent: 'center' }}>
                {/* Pagination component would go here */}
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
};
