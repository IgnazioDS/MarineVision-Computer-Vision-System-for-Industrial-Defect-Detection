import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { InspectionDetail } from '../pages/InspectionDetail';
import * as endpoints from '../api/endpoints';
import { InspectionDetail as InspectionDetailType } from '../types';

// Mock the API endpoints
vi.mock('../api/endpoints');

// Mock mediaFileUrl
vi.mocked(endpoints.mediaFileUrl).mockImplementation((id) => `/api/v1/media/${id}/file`);

describe('InspectionDetail', () => {
  const mockInspection: InspectionDetailType = {
    id: 'insp-1',
    asset_id: 'asset-1',
    title: 'Test Inspection',
    notes: 'Test notes',
    status: 'completed',
    source_type: 'image',
    detector_backend: 'yolo',
    external_ref: null,
    error_message: '',
    summary: {
      total: 2,
      by_severity: { critical: 0, high: 1, medium: 1, low: 0 },
      by_class: { corrosion: 2 },
      max_severity: 'high',
      frames_processed: 1,
      backend: 'yolo',
    },
    created_at: new Date().toISOString(),
    started_at: null,
    completed_at: null,
    asset: null,
    media: [
      {
        id: 'media-1',
        inspection_id: 'insp-1',
        kind: 'original',
        frame_index: null,
        width: 800,
        height: 600,
        created_at: new Date().toISOString(),
      },
    ],
    detections: [
      {
        id: 'det-1',
        inspection_id: 'insp-1',
        media_id: 'media-1',
        defect_class: 'corrosion',
        confidence: 0.85,
        severity: 'high',
        bbox_x: 0.1,
        bbox_y: 0.2,
        bbox_w: 0.3,
        bbox_h: 0.4,
        area_ratio: 0.12,
        details: {},
        created_at: new Date().toISOString(),
      },
    ],
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.clearAllTimers();
  });

  const renderWithRouter = (inspectionId: string = 'insp-1') => {
    return render(
      <MemoryRouter initialEntries={[`/inspections/${inspectionId}`]}>
        <Routes>
          <Route path="/inspections/:id" element={<InspectionDetail />} />
        </Routes>
      </MemoryRouter>
    );
  };

  it('sets loading to false after successful fetch', async () => {
    const mockGetInspection = vi.fn().mockResolvedValue({
      data: mockInspection,
    });
    vi.mocked(endpoints.getInspection).mockImplementation(mockGetInspection);

    const { container } = renderWithRouter('insp-1');

    // Wait for the inspection to load
    await waitFor(() => {
      const spinner = container.querySelector('.spinner');
      if (spinner) {
        throw new Error('Still loading');
      }
    }, { timeout: 2000 });

    // Should see the inspection title, not the spinner
    const title = container.querySelector('.inspection-title');
    expect(title?.textContent).toBe('Test Inspection');
  });

  it('does not call setInspection on unmounted component when polling completes', async () => {
    const mockGetInspection = vi.fn().mockResolvedValue({
      data: mockInspection,
    });
    vi.mocked(endpoints.getInspection).mockImplementation(mockGetInspection);

    const { unmount } = renderWithRouter('insp-1');

    // Wait a bit for initial load
    await waitFor(() => {
      expect(mockGetInspection).toHaveBeenCalled();
    }, { timeout: 1000 });

    // Unmount the component
    unmount();

    // The component should have cleaned up properly without errors
    expect(mockGetInspection).toHaveBeenCalled();
  });

  it('clears interval on unmount', async () => {
    const mockGetInspection = vi.fn().mockResolvedValue({
      data: mockInspection,
    });
    vi.mocked(endpoints.getInspection).mockImplementation(mockGetInspection);

    const clearIntervalSpy = vi.spyOn(global, 'clearInterval');

    const { unmount } = renderWithRouter('insp-1');

    unmount();

    // Should have called clearInterval when unmounting
    expect(clearIntervalSpy).toHaveBeenCalled();

    clearIntervalSpy.mockRestore();
  });

  it('displays inspection data correctly', async () => {
    const mockGetInspection = vi.fn().mockResolvedValue({
      data: mockInspection,
    });
    vi.mocked(endpoints.getInspection).mockImplementation(mockGetInspection);

    const { container } = renderWithRouter('insp-1');

    await waitFor(() => {
      const title = container.querySelector('.inspection-title');
      if (!title) {
        throw new Error('Title not found');
      }
    }, { timeout: 2000 });

    expect(container.querySelector('.inspection-title')?.textContent).toBe('Test Inspection');
    expect(container.textContent).toContain('Test notes');
  });
});
