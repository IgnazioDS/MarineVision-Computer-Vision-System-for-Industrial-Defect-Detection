import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listInspections, deleteInspection } from '../api/endpoints';
import {
  Spinner,
  ErrorBanner,
  EmptyState,
  StatusBadge,
  SeverityBadge,
  Pagination,
  ConfirmDialog,
} from '../components';
import { Inspection, InspectionStatus, Severity, ApiError } from '../types';

const inspectionsListStyles = `
  .inspections-page {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .inspections-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .inspections-title {
    font-size: var(--font-size-2xl);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0;
  }

  .inspections-actions {
    display: flex;
    gap: var(--spacing-md);
  }

  .new-inspection-btn {
    background-color: var(--accent);
    color: var(--bg-primary);
    padding: 0.5rem 1.25rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    border: none;
    cursor: pointer;
    text-decoration: none;
    display: inline-block;
    transition: opacity var(--transition-duration) var(--transition-easing);
  }

  .new-inspection-btn:hover {
    opacity: 0.9;
  }

  .filters {
    display: flex;
    gap: var(--spacing-md);
    flex-wrap: wrap;
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
  }

  .filter-group {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
  }

  .filter-label {
    font-size: var(--font-size-sm);
    font-weight: 600;
    color: var(--text-muted);
    margin: 0;
  }

  .filter-input {
    min-width: 150px;
  }

  .inspections-table {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    overflow: hidden;
  }

  .table-responsive {
    overflow-x: auto;
  }

  .inspection-row-link {
    text-decoration: none;
    color: inherit;
  }

  table tbody tr:hover {
    cursor: pointer;
    background-color: rgba(34, 184, 207, 0.05);
  }

  .action-buttons {
    display: flex;
    gap: var(--spacing-sm);
  }

  .action-btn {
    background: none;
    border: none;
    color: var(--accent);
    cursor: pointer;
    padding: 0.25rem 0.5rem;
    font-size: var(--font-size-sm);
    transition: color var(--transition-duration) var(--transition-easing);
  }

  .action-btn:hover {
    color: #1fa8b8;
  }

  .action-btn.delete {
    color: #E5484D;
  }

  .action-btn.delete:hover {
    color: #d63a42;
  }
`;

export const InspectionsList: React.FC = () => {
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState({
    status: '' as InspectionStatus | '',
    severity: '' as Severity | '',
  });
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    const fetchInspections = async () => {
      try {
        setLoading(true);
        setError(null);

        const res = await listInspections({
          page,
          pageSize,
          status: filters.status || undefined,
          severity: filters.severity || undefined,
        });

        setInspections(res.data);
        setTotal(res.meta?.total || 0);
      } catch (err) {
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError('Failed to load inspections');
        }
      } finally {
        setLoading(false);
      }
    };

    fetchInspections();
  }, [page, pageSize, filters]);

  const handleDelete = async (inspectionId: string) => {
    try {
      setDeleting(true);
      await deleteInspection(inspectionId);
      setInspections(inspections.filter((i) => i.id !== inspectionId));
      setDeleteConfirm(null);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      }
    } finally {
      setDeleting(false);
    }
  };

  if (loading && inspections.length === 0) {
    return <Spinner label="Loading inspections..." />;
  }

  return (
    <>
      <style>{inspectionsListStyles}</style>
      <div className="inspections-page">
        <div className="inspections-header">
          <h1 className="inspections-title">Inspections</h1>
          <div className="inspections-actions">
            <Link to="/inspections/new" className="new-inspection-btn">
              ➕ New Inspection
            </Link>
          </div>
        </div>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        <div className="filters">
          <div className="filter-group">
            <label className="filter-label">Status</label>
            <select
              className="filter-input"
              value={filters.status}
              onChange={(e) => {
                setFilters({ ...filters, status: e.target.value as InspectionStatus | '' });
                setPage(1);
              }}
            >
              <option value="">All</option>
              <option value="pending">Pending</option>
              <option value="processing">Processing</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          <div className="filter-group">
            <label className="filter-label">Severity</label>
            <select
              className="filter-input"
              value={filters.severity}
              onChange={(e) => {
                setFilters({ ...filters, severity: e.target.value as Severity | '' });
                setPage(1);
              }}
            >
              <option value="">All</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
        </div>

        {inspections.length === 0 ? (
          <EmptyState
            title="No inspections found"
            description="Start by creating a new inspection to analyze images and videos for defects."
            action={{ label: 'Create Inspection', onClick: () => window.location.href = '/inspections/new' }}
          />
        ) : (
          <>
            <div className="inspections-table">
              <div className="table-responsive">
                <table>
                  <thead>
                    <tr>
                      <th>Title</th>
                      <th>Status</th>
                      <th>Severity</th>
                      <th>Detections</th>
                      <th>Created</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {inspections.map((inspection) => (
                      <tr key={inspection.id}>
                        <td>
                          <Link
                            to={`/inspections/${inspection.id}`}
                            className="inspection-row-link"
                          >
                            {inspection.title}
                          </Link>
                        </td>
                        <td>
                          <StatusBadge status={inspection.status} />
                        </td>
                        <td>
                          {inspection.summary?.max_severity ? (
                            <SeverityBadge severity={inspection.summary.max_severity} />
                          ) : (
                            <span style={{ color: 'var(--text-muted)' }}>—</span>
                          )}
                        </td>
                        <td>{inspection.summary?.total || 0}</td>
                        <td style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-muted)' }}>
                          {new Date(inspection.created_at).toLocaleDateString()}
                        </td>
                        <td>
                          <div className="action-buttons">
                            <Link to={`/inspections/${inspection.id}`} className="action-btn">
                              View
                            </Link>
                            <button
                              className="action-btn delete"
                              onClick={() => setDeleteConfirm(inspection.id)}
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <Pagination
              currentPage={page}
              pageSize={pageSize}
              total={total}
              onPageChange={setPage}
            />
          </>
        )}

        {deleteConfirm && (
          <ConfirmDialog
            title="Delete Inspection"
            message="This will permanently delete the inspection and all its associated data. This action cannot be undone."
            confirmLabel="Delete"
            cancelLabel="Cancel"
            isDestructive
            onConfirm={() => handleDelete(deleteConfirm)}
            onCancel={() => setDeleteConfirm(null)}
          />
        )}
      </div>
    </>
  );
};
