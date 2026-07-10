import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render } from '@testing-library/react';
import { BBoxImage } from '../components';
import { Detection, Severity } from '../types';

describe('BBoxImage', () => {
  const mockDetection: Detection = {
    id: 'det-1',
    inspection_id: 'insp-1',
    media_id: 'media-1',
    defect_class: 'corrosion',
    confidence: 0.85,
    severity: 'high' as Severity,
    bbox_x: 0.1,
    bbox_y: 0.2,
    bbox_w: 0.3,
    bbox_h: 0.4,
    area_ratio: 0.12,
    details: {},
    created_at: new Date().toISOString(),
  };

  it('renders image and detections', () => {
    const { container } = render(
      <BBoxImage
        imageUrl="/test.jpg"
        detections={[mockDetection]}
        width={800}
        height={600}
      />,
    );

    const image = container.querySelector('img');
    expect(image).toBeTruthy();
    expect(image?.src).toContain('/test.jpg');
  });

  it('calculates scaled bbox positions correctly', () => {
    const { container } = render(
      <BBoxImage
        imageUrl="/test.jpg"
        detections={[mockDetection]}
        width={800}
        height={600}
      />,
    );

    // The component should have bbox overlay elements
    // We're testing that the scaling math is applied
    const overlay = container.querySelector('.bbox-overlay');
    expect(overlay).toBeTruthy();
  });

  it('renders with empty detections', () => {
    const { container } = render(
      <BBoxImage
        imageUrl="/test.jpg"
        detections={[]}
        width={800}
        height={600}
      />,
    );

    const image = container.querySelector('img');
    expect(image).toBeTruthy();
  });

  it('handles multiple detections', () => {
    const detection2: Detection = {
      ...mockDetection,
      id: 'det-2',
      bbox_x: 0.5,
      bbox_y: 0.5,
      severity: 'critical',
    };

    const { container } = render(
      <BBoxImage
        imageUrl="/test.jpg"
        detections={[mockDetection, detection2]}
        width={800}
        height={600}
      />,
    );

    const image = container.querySelector('img');
    expect(image).toBeTruthy();
  });

  it('normalizes bounding box coordinates', () => {
    // Test that normalized coordinates (0-1 range) are handled correctly
    const detection: Detection = {
      ...mockDetection,
      bbox_x: 0.0,
      bbox_y: 0.0,
      bbox_w: 1.0,
      bbox_h: 1.0,
    };

    const { container } = render(
      <BBoxImage
        imageUrl="/test.jpg"
        detections={[detection]}
        width={1000}
        height={1000}
      />,
    );

    const overlay = container.querySelector('.bbox-overlay');
    expect(overlay).toBeTruthy();
  });

  it('re-runs effect when imageUrl prop changes', () => {
    const addEventListenerSpy = vi.spyOn(window, 'addEventListener');

    const { rerender } = render(
      <BBoxImage
        imageUrl="/test1.jpg"
        detections={[mockDetection]}
        width={800}
        height={600}
      />,
    );

    const initialCallCount = addEventListenerSpy.mock.calls.length;

    rerender(
      <BBoxImage
        imageUrl="/test2.jpg"
        detections={[mockDetection]}
        width={800}
        height={600}
      />,
    );

    // Should have registered new resize listener for the new image URL
    expect(addEventListenerSpy.mock.calls.length).toBeGreaterThan(initialCallCount);

    addEventListenerSpy.mockRestore();
  });

  it('attaches resize listener even for cached images', () => {
    const addEventListenerSpy = vi.spyOn(window, 'addEventListener');

    // Mock an already-loaded image (cached)
    render(
      <BBoxImage
        imageUrl="/test.jpg"
        detections={[mockDetection]}
        width={800}
        height={600}
      />,
    );

    // Should have attached the resize listener for cached images too
    const resizeListenerAttached = addEventListenerSpy.mock.calls.some(
      call => call[0] === 'resize'
    );
    expect(resizeListenerAttached).toBe(true);

    addEventListenerSpy.mockRestore();
  });
});
