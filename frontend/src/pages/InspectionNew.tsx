import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createInspection, listAssets, createAsset } from '../api/endpoints';
import { FileDropzone, ErrorBanner, Spinner } from '../components';
import { Asset, AssetCreate, ApiError } from '../types';

const inspectionNewStyles = `
  .inspection-new-page {
    max-width: 800px;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .form-section {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .form-group {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
  }

  .form-label {
    font-weight: 600;
    color: var(--text-primary);
    font-size: var(--font-size-sm);
  }

  .form-input,
  .form-select,
  .form-textarea {
    background-color: var(--bg-primary);
    border: 1px solid var(--border-color);
    color: var(--text-primary);
    padding: var(--spacing-md);
    border-radius: var(--border-radius-md);
    font-family: inherit;
    font-size: var(--font-size-sm);
  }

  .form-input:focus,
  .form-select:focus,
  .form-textarea:focus {
    outline: none;
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(34, 184, 207, 0.1);
  }

  .asset-select-group {
    display: flex;
    gap: var(--spacing-md);
  }

  .form-select {
    flex: 1;
  }

  .asset-quick-create {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
  }

  .asset-quick-create-toggle {
    background: none;
    border: none;
    color: var(--accent);
    cursor: pointer;
    font-size: var(--font-size-sm);
    text-decoration: underline;
    padding: 0;
    align-self: flex-start;
  }

  .asset-create-form {
    background-color: var(--bg-primary);
    border: 1px solid var(--border-color);
    padding: var(--spacing-md);
    border-radius: var(--border-radius-md);
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
  }

  .form-actions {
    display: flex;
    gap: var(--spacing-md);
    justify-content: flex-end;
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

  .btn-primary:hover:not(:disabled) {
    opacity: 0.9;
  }

  .btn-secondary {
    background-color: var(--bg-panel);
    color: var(--text-primary);
    border: 1px solid var(--border-color);
  }

  .btn-secondary:hover:not(:disabled) {
    border-color: var(--accent);
  }

  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .loading-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(0, 0, 0, 0.5);
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 999;
  }
`;

export const InspectionNew: React.FC = () => {
  const navigate = useNavigate();
  const [files, setFiles] = useState<File[]>([]);
  const [title, setTitle] = useState('');
  const [notes, setNotes] = useState('');
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedAssetId, setSelectedAssetId] = useState('');
  const [showAssetCreate, setShowAssetCreate] = useState(false);
  const [newAssetName, setNewAssetName] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchAssets = async () => {
      try {
        setLoading(true);
        const res = await listAssets(1, 100);
        setAssets(res.data);
        if (res.data.length > 0) {
          setSelectedAssetId(res.data[0].id);
        }
      } catch (err) {
        if (err instanceof ApiError) {
          setError(err.message);
        }
      } finally {
        setLoading(false);
      }
    };

    fetchAssets();
  }, []);

  const handleCreateAsset = async () => {
    if (!newAssetName.trim()) {
      setError('Asset name is required');
      return;
    }

    try {
      const newAsset: AssetCreate = {
        name: newAssetName,
        asset_type: 'other',
      };
      const res = await createAsset(newAsset);
      setAssets([...assets, res.data]);
      setSelectedAssetId(res.data.id);
      setNewAssetName('');
      setShowAssetCreate(false);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      }
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!files.length) {
      setError('Please select a file');
      return;
    }

    if (!selectedAssetId) {
      setError('Please select or create an asset');
      return;
    }

    try {
      setSubmitting(true);
      const formData = new FormData();
      formData.append('file', files[0]);
      formData.append('asset_id', selectedAssetId);
      if (title) formData.append('title', title);
      if (notes) formData.append('notes', notes);

      const res = await createInspection(formData);
      navigate(`/inspections/${res.data.id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError('Failed to create inspection');
      }
      setSubmitting(false);
    }
  };

  if (loading) {
    return <Spinner label="Loading..." />;
  }

  return (
    <>
      <style>{inspectionNewStyles}</style>
      <div className="inspection-new-page">
        <h1>New Inspection</h1>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        <form onSubmit={handleSubmit}>
          <div className="form-section">
            <h2 style={{ margin: '0 0 var(--spacing-lg) 0', fontSize: 'var(--font-size-lg)' }}>
              Select Media
            </h2>
            <FileDropzone onFilesSelected={setFiles} maxFiles={1} />
          </div>

          <div className="form-section">
            <h2 style={{ margin: '0 0 var(--spacing-lg) 0', fontSize: 'var(--font-size-lg)' }}>
              Asset
            </h2>

            <div className="form-group">
              <label className="form-label">Select Asset</label>
              <div className="asset-select-group">
                <select
                  className="form-select"
                  value={selectedAssetId}
                  onChange={(e) => {
                    setSelectedAssetId(e.target.value);
                    setShowAssetCreate(false);
                  }}
                >
                  <option value="">Choose an asset...</option>
                  {assets.map((asset) => (
                    <option key={asset.id} value={asset.id}>
                      {asset.name}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                className="asset-quick-create-toggle"
                onClick={() => setShowAssetCreate(!showAssetCreate)}
              >
                {showAssetCreate ? 'Cancel' : 'Create new asset'}
              </button>
            </div>

            {showAssetCreate && (
              <div className="asset-create-form">
                <input
                  type="text"
                  className="form-input"
                  placeholder="Asset name"
                  value={newAssetName}
                  onChange={(e) => setNewAssetName(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleCreateAsset}
                  style={{ width: '100%' }}
                >
                  Create Asset
                </button>
              </div>
            )}
          </div>

          <div className="form-section">
            <h2 style={{ margin: '0 0 var(--spacing-lg) 0', fontSize: 'var(--font-size-lg)' }}>
              Details
            </h2>

            <div className="form-group">
              <label className="form-label">Title (optional)</label>
              <input
                type="text"
                className="form-input"
                placeholder="Inspection title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Notes (optional)</label>
              <textarea
                className="form-input"
                placeholder="Additional notes about this inspection"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={4}
              />
            </div>
          </div>

          <div className="form-actions">
            <button type="button" className="btn btn-secondary" onClick={() => navigate('/inspections')}>
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting || !files.length || !selectedAssetId}
            >
              {submitting ? 'Creating...' : 'Create Inspection'}
            </button>
          </div>
        </form>

        {submitting && (
          <div className="loading-overlay">
            <Spinner label="Creating inspection..." />
          </div>
        )}
      </div>
    </>
  );
};
