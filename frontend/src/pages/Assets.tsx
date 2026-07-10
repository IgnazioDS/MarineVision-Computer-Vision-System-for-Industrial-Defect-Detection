import React, { useEffect, useState } from 'react';
import { listAssets, createAsset, updateAsset, deleteAsset } from '../api/endpoints';
import {
  Spinner,
  ErrorBanner,
  EmptyState,
  Pagination,
  ConfirmDialog,
} from '../components';
import { Asset, AssetCreate, AssetUpdate, AssetType, ApiError } from '../types';

const assetsStyles = `
  .assets-page {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .assets-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .new-asset-btn {
    background-color: var(--accent);
    color: var(--bg-primary);
    padding: 0.5rem 1.25rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    border: none;
    cursor: pointer;
    transition: opacity var(--transition-duration) var(--transition-easing);
  }

  .new-asset-btn:hover {
    opacity: 0.9;
  }

  .assets-table {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    overflow: hidden;
  }

  .table-responsive {
    overflow-x: auto;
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

  .modal {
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

  .modal-content {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-2xl);
    max-width: 500px;
    width: 90%;
    max-height: 80vh;
    overflow-y: auto;
  }

  .modal-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-lg) 0;
  }

  .form-group {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
    margin-bottom: var(--spacing-md);
  }

  .form-label {
    font-weight: 600;
    color: var(--text-primary);
    font-size: var(--font-size-sm);
  }

  .form-input,
  .form-select {
    background-color: var(--bg-primary);
    border: 1px solid var(--border-color);
    color: var(--text-primary);
    padding: var(--spacing-md);
    border-radius: var(--border-radius-md);
    font-family: inherit;
    font-size: var(--font-size-sm);
  }

  .form-input:focus,
  .form-select:focus {
    outline: none;
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(34, 184, 207, 0.1);
  }

  .modal-actions {
    display: flex;
    gap: var(--spacing-md);
    justify-content: flex-end;
    margin-top: var(--spacing-lg);
  }

  .btn {
    padding: 0.5rem 1.25rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    border: none;
    cursor: pointer;
    font-size: var(--font-size-sm);
    transition: all var(--transition-duration) var(--transition-easing);
  }

  .btn-primary {
    background-color: var(--accent);
    color: var(--bg-primary);
  }

  .btn-primary:hover {
    opacity: 0.9;
  }

  .btn-secondary {
    background-color: var(--bg-panel);
    color: var(--text-primary);
    border: 1px solid var(--border-color);
  }

  .btn-secondary:hover {
    border-color: var(--accent);
  }
`;

const assetTypes: AssetType[] = [
  'vessel',
  'crane',
  'pipeline',
  'engine',
  'pump',
  'generator',
  'electrical_panel',
  'hull',
  'deck_equipment',
  'other',
];

type FormMode = 'create' | 'edit';

export const Assets: React.FC = () => {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [total, setTotal] = useState(0);
  const [showModal, setShowModal] = useState(false);
  const [formMode, setFormMode] = useState<FormMode>('create');
  const [editingAsset, setEditingAsset] = useState<Asset | null>(null);
  const [formData, setFormData] = useState<AssetCreate>({ name: '', asset_type: 'other' });
  const [submitting, setSubmitting] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  useEffect(() => {
    fetchAssets();
  }, [page]);

  const fetchAssets = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await listAssets(page, pageSize);
      setAssets(res.data);
      setTotal(res.meta?.total || 0);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError('Failed to load assets');
      }
    } finally {
      setLoading(false);
    }
  };

  const openCreateForm = () => {
    setFormMode('create');
    setEditingAsset(null);
    setFormData({ name: '', asset_type: 'other' });
    setShowModal(true);
  };

  const openEditForm = (asset: Asset) => {
    setFormMode('edit');
    setEditingAsset(asset);
    setFormData({
      name: asset.name,
      asset_type: asset.asset_type,
      location: asset.location,
      description: asset.description,
      external_id: asset.external_id,
    });
    setShowModal(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!formData.name.trim()) {
      setError('Asset name is required');
      return;
    }

    try {
      setSubmitting(true);

      if (formMode === 'create') {
        const res = await createAsset(formData);
        setAssets([res.data, ...assets]);
      } else if (editingAsset) {
        const updateData: AssetUpdate = {
          name: formData.name,
          asset_type: formData.asset_type,
          location: formData.location || '',
          description: formData.description || '',
          external_id: formData.external_id || null,
        };
        const res = await updateAsset(editingAsset.id, updateData);
        setAssets(assets.map((a) => (a.id === res.data.id ? res.data : a)));
      }

      setShowModal(false);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (assetId: string) => {
    try {
      await deleteAsset(assetId);
      setAssets(assets.filter((a) => a.id !== assetId));
      setDeleteConfirm(null);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      }
    }
  };

  if (loading && assets.length === 0) {
    return <Spinner label="Loading assets..." />;
  }

  return (
    <>
      <style>{assetsStyles}</style>
      <div className="assets-page">
        <div className="assets-header">
          <h1 style={{ margin: 0 }}>Assets</h1>
          <button className="new-asset-btn" onClick={openCreateForm}>
            ➕ New Asset
          </button>
        </div>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        {assets.length === 0 ? (
          <EmptyState
            title="No assets found"
            description="Create your first asset to start tracking inspections."
            action={{ label: 'Create Asset', onClick: openCreateForm }}
          />
        ) : (
          <>
            <div className="assets-table">
              <div className="table-responsive">
                <table>
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Type</th>
                      <th>Location</th>
                      <th>Description</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {assets.map((asset) => (
                      <tr key={asset.id}>
                        <td style={{ fontWeight: 500 }}>{asset.name}</td>
                        <td style={{ textTransform: 'capitalize' }}>{asset.asset_type}</td>
                        <td>{asset.location || '—'}</td>
                        <td style={{ maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          {asset.description || '—'}
                        </td>
                        <td>
                          <div className="action-buttons">
                            <button
                              className="action-btn"
                              onClick={() => openEditForm(asset)}
                            >
                              Edit
                            </button>
                            <button
                              className="action-btn delete"
                              onClick={() => setDeleteConfirm(asset.id)}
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

        {showModal && (
          <div className="modal" onClick={() => setShowModal(false)}>
            <div className="modal-content" onClick={(e) => e.stopPropagation()}>
              <h2 className="modal-title">
                {formMode === 'create' ? 'Create Asset' : 'Edit Asset'}
              </h2>

              <form onSubmit={handleSubmit}>
                <div className="form-group">
                  <label className="form-label">Name *</label>
                  <input
                    type="text"
                    className="form-input"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    required
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Type</label>
                  <select
                    className="form-select"
                    value={formData.asset_type || 'other'}
                    onChange={(e) =>
                      setFormData({ ...formData, asset_type: e.target.value as AssetType })
                    }
                  >
                    {assetTypes.map((type) => (
                      <option key={type} value={type}>
                        {type.replace(/_/g, ' ')}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Location</label>
                  <input
                    type="text"
                    className="form-input"
                    value={formData.location || ''}
                    onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Description</label>
                  <textarea
                    className="form-input"
                    value={formData.description || ''}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    rows={4}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">External ID</label>
                  <input
                    type="text"
                    className="form-input"
                    value={formData.external_id || ''}
                    onChange={(e) => setFormData({ ...formData, external_id: e.target.value })}
                  />
                </div>

                <div className="modal-actions">
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => setShowModal(false)}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={submitting}
                  >
                    {submitting ? 'Saving...' : 'Save'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {deleteConfirm && (
          <ConfirmDialog
            title="Delete Asset"
            message="This will delete the asset and all its associated inspections. This action cannot be undone."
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
