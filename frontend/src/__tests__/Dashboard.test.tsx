import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { Dashboard } from '../pages';
import { StatsOverview } from '../types';

const mockStats: StatsOverview = {
  assets_total: 5,
  inspections_total: 20,
  detections_total: 45,
  inspections_by_status: {
    pending: 2,
    processing: 1,
    completed: 16,
    failed: 1,
  },
  detections_by_severity: {
    critical: 10,
    high: 15,
    medium: 15,
    low: 5,
  },
  detections_by_class: {
    corrosion: 20,
    crack: 15,
    leak: 10,
  },
  inspections_per_day: [
    { date: '2026-07-01', count: 1 },
    { date: '2026-07-02', count: 2 },
    { date: '2026-07-03', count: 3 },
  ],
  top_assets: [
    {
      asset_id: 'asset-1',
      asset_name: 'Engine A',
      detections: 15,
      critical: 5,
    },
  ],
};

describe('Dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    global.fetch = vi.fn((url: string | URL | Request) => {
      const urlStr = typeof url === 'string' ? url : url instanceof URL ? url.toString() : (url as Request).url;
      if (urlStr.includes('/stats/overview')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              success: true,
              data: mockStats,
              error: null,
              meta: null,
            }),
            { status: 200, headers: { 'content-type': 'application/json' } },
          ),
        );
      }

      if (urlStr.includes('/inspections')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              success: true,
              data: [
                {
                  id: 'insp-1',
                  asset_id: 'asset-1',
                  title: 'Test Inspection',
                  notes: '',
                  status: 'completed',
                  source_type: 'image',
                  detector_backend: 'classical',
                  external_ref: null,
                  error_message: '',
                  summary: {
                    total: 3,
                    by_severity: {
                      critical: 1,
                      high: 1,
                      medium: 1,
                      low: 0,
                    },
                    by_class: { corrosion: 2, crack: 1 },
                    max_severity: 'critical',
                    frames_processed: 1,
                    backend: 'classical',
                  },
                  created_at: new Date().toISOString(),
                  started_at: null,
                  completed_at: null,
                },
              ],
              error: null,
              meta: { total: 1, page: 1, page_size: 5 },
            }),
            { status: 200, headers: { 'content-type': 'application/json' } },
          ),
        );
      }

      return Promise.reject(new Error('Not found'));
    });
  });

  it('renders dashboard title', async () => {
    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeTruthy();
    });
  });

  it('displays stat cards with correct values', async () => {
    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Total Assets')).toBeTruthy();
      expect(screen.getByText(String(mockStats.assets_total))).toBeTruthy();
    });
  });

  it('displays inspections total', async () => {
    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Total Inspections')).toBeTruthy();
      expect(screen.getByText(String(mockStats.inspections_total))).toBeTruthy();
    });
  });

  it('displays detections total', async () => {
    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Total Detections')).toBeTruthy();
      expect(screen.getByText(String(mockStats.detections_total))).toBeTruthy();
    });
  });

  it('displays recent inspections', async () => {
    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Recent Inspections')).toBeTruthy();
      expect(screen.getByText('Test Inspection')).toBeTruthy();
    });
  });

  it('handles loading state', () => {
    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>,
    );

    expect(screen.getByText(/Loading/i)).toBeTruthy();
  });
});
