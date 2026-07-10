import React, { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getInspection, createReport, mediaFileUrl } from '../api/endpoints';
import {
  Spinner,
  ErrorBanner,
  StatusBadge,
  SeverityBadge,
  BBoxImage,
  ConfirmDialog,
} from '../components';
import { InspectionDetail as InspectionDetailType, ApiError } from '../types';

const inspectionDetailStyles = `
  .inspection-detail-page {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-lg);
  }

  .inspection-header {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
  }

  .inspection-header-info {
    flex: 1;
  }

  .inspection-title {
    font-size: var(--font-size-2xl);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-md) 0;
  }

  .inspection-meta {
    display: flex;
    gap: var(--spacing-lg);
    flex-wrap: wrap;
    color: var(--text-muted);
    font-size: var(--font-size-sm);
  }

  .inspection-header-actions {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-sm);
  }

  .report-btn {
    padding: 0.5rem 1rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    font-size: var(--font-size-sm);
    border: 1px solid var(--border-color);
    background-color: var(--bg-primary);
    color: var(--text-primary);
    cursor: pointer;
    transition: all var(--transition-duration) var(--transition-easing);
  }

  .report-btn:hover {
    border-color: var(--accent);
    background-color: rgba(34, 184, 207, 0.1);
  }

  .report-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .summary-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: var(--spacing-md);
  }

  .summary-card {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-md);
    text-align: center;
  }

  .summary-label {
    color: var(--text-muted);
    font-size: var(--font-size-xs);
    font-weight: 600;
    text-transform: uppercase;
    margin-bottom: var(--spacing-sm);
  }

  .summary-value {
    font-size: var(--font-size-xl);
    font-weight: 700;
    color: var(--text-primary);
  }

  .media-container {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
  }

  .media-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-lg) 0;
  }

  .frame-strip {
    display: flex;
    gap: var(--spacing-md);
    overflow-x: auto;
    padding-bottom: var(--spacing-md);
  }

  .frame-thumbnail {
    flex-shrink: 0;
    width: 80px;
    height: 80px;
    border: 2px solid var(--border-color);
    border-radius: var(--border-radius-md);
    cursor: pointer;
    overflow: hidden;
    transition: all var(--transition-duration) var(--transition-easing);
  }

  .frame-thumbnail:hover {
    border-color: var(--accent);
  }

  .frame-thumbnail.active {
    border-color: var(--accent);
    box-shadow: 0 0 0 1px var(--accent);
  }

  .frame-thumbnail img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .detections-section {
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
  }

  .detections-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-lg) 0;
  }

  .detections-table {
    overflow-x: auto;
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

  .error-section {
    background-color: rgba(229, 72, 77, 0.15);
    border: 1px solid rgba(229, 72, 77, 0.3);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-lg);
  }

  .error-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: #E5484D;
    margin: 0 0 var(--spacing-md) 0;
  }

  .error-message {
    color: #E5484D;
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
  }

  @media (max-width: 768px) {
    .inspection-header {
      flex-direction: column;
    }

    .summary-grid {
      grid-template-columns: repeat(2, 1fr);
    }
  }
`;

export const InspectionDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [inspection, setInspection] = useState<InspectionDetailType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedFrameIndex, setSelectedFrameIndex] = useState<number | null>(null);
  const [reportGenerating, setReportGenerating] = useState(false);
  const [reportFormat, setReportFormat] = useState<'html' | 'pdf' | 'json' | null>(null);
  const isMountedRef = useRef(true);

  useEffect(() => {
    if (!id) return;
    // Reset on (re)mount. Without this, React 18 StrictMode's mount→unmount→mount
    // cycle leaves the ref false (the unmount sets it false and the remount never
    // restores it), so the success handler below skips setLoading(false) and the
    // page hangs on the spinner forever.
    isMountedRef.current = true;

    const fetchInspection = async () => {
      try {
        setLoading(true);
        setError(null);
        const res = await getInspection(id);
        if (isMountedRef.current) {
          setInspection(res.data);

          // Find first frame if it's a video
          const frameMedia = res.data.media.find((m) => m.kind === 'frame' || m.kind === 'frame_annotated');
          if (frameMedia) {
            setSelectedFrameIndex(frameMedia.frame_index);
          }
          setLoading(false);
        }
      } catch (err) {
        if (isMountedRef.current) {
          if (err instanceof ApiError) {
            setError(err.message);
          } else {
            setError('Failed to load inspection');
          }
          setLoading(false);
        }
      }
    };

    const pollInterval = setInterval(async () => {
      if (!isMountedRef.current) return;
      try {
        const res = await getInspection(id);
        if (isMountedRef.current) {
          setInspection(res.data);

          if (!['pending', 'processing'].includes(res.data.status)) {
            clearInterval(pollInterval);
            setLoading(false);
          }
        }
      } catch (err) {
        // Silently ignore polling errors
      }
    }, 2500);

    fetchInspection();

    return () => {
      isMountedRef.current = false;
      clearInterval(pollInterval);
    };
  }, [id]);

  const handleGenerateReport = async (format: 'html' | 'pdf' | 'json') => {
    if (!inspection) return;

    try {
      setReportGenerating(true);
      setReportFormat(format);
      const res = await createReport(inspection.id, format);

      // Trigger download
      const fileUrl = `/api/v1/reports/${res.data.id}/file`;
      const a = document.createElement('a');
      a.href = fileUrl;
      a.download = `inspection-${inspection.id}.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      }
    } finally {
      setReportGenerating(false);
      setReportFormat(null);
    }
  };

  if (loading) {
    return <Spinner label="Loading inspection..." />;
  }

  if (!inspection) {
    return <ErrorBanner message={error || 'Failed to load inspection'} />;
  }

  // Get the original or frame media to display
  const displayMedia = inspection.media.find(
    (m) =>
      (selectedFrameIndex !== null && m.frame_index === selectedFrameIndex && m.kind === 'frame') ||
      (selectedFrameIndex === null && m.kind === 'original'),
  ) || inspection.media[0];

  const frameMedias = inspection.media.filter((m) => m.kind === 'frame' || m.kind === 'frame_annotated');
  const detections = selectedFrameIndex !== null ? inspection.detections.filter((d) => {
    const media = inspection.media.find((m) => m.id === d.media_id);
    return media?.frame_index === selectedFrameIndex;
  }) : inspection.detections;

  return (
    <>
      <style>{inspectionDetailStyles}</style>
      <div className="inspection-detail-page">
        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        <div className="inspection-header">
          <div className="inspection-header-info">
            <h1 className="inspection-title">{inspection.title}</h1>
            <div className="inspection-meta">
              <div>
                <strong>Status:</strong> <StatusBadge status={inspection.status} />
              </div>
              <div>
                <strong>Backend:</strong> {inspection.detector_backend || 'N/A'}
              </div>
              <div>
                <strong>Created:</strong> {new Date(inspection.created_at).toLocaleString()}
              </div>
              {inspection.summary && (
                <div>
                  <strong>Severity:</strong>{' '}
                  {inspection.summary.max_severity ? (
                    <SeverityBadge severity={inspection.summary.max_severity} />
                  ) : (
                    'N/A'
                  )}
                </div>
              )}
            </div>
            {inspection.notes && (
              <p style={{ marginTop: 'var(--spacing-md)', color: 'var(--text-muted)' }}>
                <strong>Notes:</strong> {inspection.notes}
              </p>
            )}
          </div>

          {inspection.status === 'completed' && (
            <div className="inspection-header-actions">
              <button
                className="report-btn"
                onClick={() => handleGenerateReport('html')}
                disabled={reportGenerating}
              >
                {reportGenerating && reportFormat === 'html' ? '⟳' : '📄'} HTML
              </button>
              <button
                className="report-btn"
                onClick={() => handleGenerateReport('pdf')}
                disabled={reportGenerating}
              >
                {reportGenerating && reportFormat === 'pdf' ? '⟳' : '📕'} PDF
              </button>
              <button
                className="report-btn"
                onClick={() => handleGenerateReport('json')}
                disabled={reportGenerating}
              >
                {reportGenerating && reportFormat === 'json' ? '⟳' : '{}'}  JSON
              </button>
            </div>
          )}
        </div>

        {inspection.status === 'processing' && (
          <ErrorBanner message="⟳ This inspection is still being processed. Results will appear here shortly." />
        )}

        {inspection.status === 'failed' && inspection.error_message && (
          <div className="error-section">
            <h3 className="error-title">Processing Failed</h3>
            <p className="error-message">{inspection.error_message}</p>
          </div>
        )}

        {inspection.summary && (
          <div className="summary-grid">
            <div className="summary-card">
              <div className="summary-label">Total Detections</div>
              <div className="summary-value">{inspection.summary.total}</div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Critical</div>
              <div className="summary-value" style={{ color: '#E5484D' }}>
                {inspection.summary.by_severity.critical}
              </div>
            </div>
            <div className="summary-card">
              <div className="summary-label">High</div>
              <div className="summary-value" style={{ color: '#F76B15' }}>
                {inspection.summary.by_severity.high}
              </div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Medium</div>
              <div className="summary-value" style={{ color: '#FFC53D' }}>
                {inspection.summary.by_severity.medium}
              </div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Low</div>
              <div className="summary-value" style={{ color: '#46A758' }}>
                {inspection.summary.by_severity.low}
              </div>
            </div>
          </div>
        )}

        {displayMedia && (
          <div className="media-container">
            <h3 className="media-title">
              {frameMedias.length > 0 ? `Frame ${selectedFrameIndex}` : 'Image'}
            </h3>
            <BBoxImage
              imageUrl={mediaFileUrl(displayMedia.id)}
              detections={detections}
              width={displayMedia.width}
              height={displayMedia.height}
              annotated={false}
            />

            {frameMedias.length > 0 && (
              <>
                <h4 style={{ marginTop: 'var(--spacing-lg)', fontSize: 'var(--font-size-sm)' }}>
                  Frames
                </h4>
                <div className="frame-strip">
                  {frameMedias.map((media) => (
                    <div
                      key={media.id}
                      className={`frame-thumbnail ${selectedFrameIndex === media.frame_index ? 'active' : ''}`}
                      onClick={() => setSelectedFrameIndex(media.frame_index)}
                    >
                      <img src={mediaFileUrl(media.id)} alt={`Frame ${media.frame_index}`} />
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        )}

        {detections.length > 0 && (
          <div className="detections-section">
            <h3 className="detections-title">Detections ({detections.length})</h3>
            <div className="detections-table">
              <table>
                <thead>
                  <tr>
                    <th>Class</th>
                    <th>Severity</th>
                    <th>Confidence</th>
                    <th>Area Ratio</th>
                  </tr>
                </thead>
                <tbody>
                  {detections.map((detection) => (
                    <tr key={detection.id}>
                      <td style={{ textTransform: 'capitalize' }}>{detection.defect_class.replace(/_/g, ' ')}</td>
                      <td>
                        <SeverityBadge severity={detection.severity} />
                      </td>
                      <td>{(detection.confidence * 100).toFixed(1)}%</td>
                      <td>{(detection.area_ratio * 100).toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </>
  );
};
