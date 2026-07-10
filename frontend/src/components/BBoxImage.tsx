import React, { useRef, useState, useEffect } from 'react';
import { Detection, Severity } from '../types';

interface BBoxImageProps {
  imageUrl: string;
  detections: Detection[];
  width: number;
  height: number;
  annotated?: boolean;
}

const bboxImageStyles = `
  .bbox-image-container {
    position: relative;
    display: inline-block;
    width: 100%;
    max-width: 100%;
    background-color: var(--bg-primary);
    border-radius: var(--border-radius-lg);
    overflow: hidden;
  }

  .bbox-image {
    display: block;
    width: 100%;
    height: auto;
  }

  .bbox-overlay {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
  }

  .bbox-rect {
    position: absolute;
    border: 2px solid;
    box-sizing: border-box;
    cursor: pointer;
    transition: all 150ms ease-in-out;
  }

  .bbox-rect.critical {
    border-color: #E5484D;
  }

  .bbox-rect.high {
    border-color: #F76B15;
  }

  .bbox-rect.medium {
    border-color: #FFC53D;
  }

  .bbox-rect.low {
    border-color: #46A758;
  }

  .bbox-rect:hover {
    background-color: rgba(34, 184, 207, 0.1);
    z-index: 10;
  }

  .bbox-label {
    position: absolute;
    top: -24px;
    left: 0;
    background-color: rgba(0, 0, 0, 0.7);
    color: white;
    padding: 2px 6px;
    border-radius: 3px;
    font-size: 12px;
    font-weight: 500;
    white-space: nowrap;
    z-index: 20;
  }

  .bbox-tooltip {
    position: absolute;
    bottom: 100%;
    left: 50%;
    transform: translateX(-50%);
    background-color: rgba(0, 0, 0, 0.9);
    color: white;
    padding: 8px 12px;
    border-radius: 4px;
    font-size: 12px;
    white-space: nowrap;
    z-index: 30;
    margin-bottom: 8px;
    pointer-events: none;
  }

  .bbox-tooltip::after {
    content: '';
    position: absolute;
    top: 100%;
    left: 50%;
    transform: translateX(-50%);
    border: 4px solid transparent;
    border-top-color: rgba(0, 0, 0, 0.9);
  }

  .bbox-controls {
    display: flex;
    gap: var(--spacing-sm);
    margin-top: var(--spacing-md);
  }

  .bbox-toggle {
    padding: 0.5rem 1rem;
    background-color: var(--bg-panel);
    border: 1px solid var(--border-color);
    color: var(--text-primary);
    border-radius: var(--border-radius-md);
    cursor: pointer;
    font-size: var(--font-size-sm);
    font-weight: 500;
    transition: all var(--transition-duration) var(--transition-easing);
  }

  .bbox-toggle.active {
    background-color: var(--accent);
    border-color: var(--accent);
    color: var(--bg-primary);
  }

  .bbox-toggle:hover {
    border-color: var(--accent);
  }
`;

const severityColorMap: Record<Severity, string> = {
  critical: '#E5484D',
  high: '#F76B15',
  medium: '#FFC53D',
  low: '#46A758',
};

export const BBoxImage: React.FC<BBoxImageProps> = ({
  imageUrl,
  detections,
  width,
  height,
  annotated = false,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const [showAnnotated, setShowAnnotated] = useState(annotated);
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  const [containerDimensions, setContainerDimensions] = useState({ width: 0, height: 0 });

  useEffect(() => {
    const img = imageRef.current;
    if (!img) return;

    const updateDimensions = () => {
      const rect = img.getBoundingClientRect();
      setContainerDimensions({ width: rect.width, height: rect.height });
    };

    // Measure now (covers already-cached images) and on load.
    updateDimensions();
    img.addEventListener('load', updateDimensions);
    window.addEventListener('resize', updateDimensions);

    // A ResizeObserver keeps the overlay locked to the image's ACTUAL rendered
    // size for every reflow — first layout after load, container/sidebar
    // changes, font swaps — not just window resizes. Without this the box is
    // computed from a stale measurement and only corrects on a manual resize.
    let observer: ResizeObserver | undefined;
    if (typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(updateDimensions);
      observer.observe(img);
    }

    return () => {
      img.removeEventListener('load', updateDimensions);
      window.removeEventListener('resize', updateDimensions);
      observer?.disconnect();
    };
  }, [imageUrl]);

  const scaleX = containerDimensions.width / width;
  const scaleY = containerDimensions.height / height;

  return (
    <>
      <style>{bboxImageStyles}</style>
      <div className="bbox-image-container" ref={containerRef}>
        <img ref={imageRef} src={imageUrl} alt="Inspection" className="bbox-image" />
        {!showAnnotated && detections.length > 0 && (
          <div className="bbox-overlay">
            {detections.map((detection, index) => {
              const pixelX = detection.bbox_x * containerDimensions.width;
              const pixelY = detection.bbox_y * containerDimensions.height;
              const pixelW = detection.bbox_w * containerDimensions.width;
              const pixelH = detection.bbox_h * containerDimensions.height;

              return (
                <div
                  key={detection.id}
                  className={`bbox-rect ${detection.severity}`}
                  style={{
                    left: `${pixelX}px`,
                    top: `${pixelY}px`,
                    width: `${pixelW}px`,
                    height: `${pixelH}px`,
                  }}
                  onMouseEnter={() => setHoveredIndex(index)}
                  onMouseLeave={() => setHoveredIndex(null)}
                >
                  {hoveredIndex === index && (
                    <div className="bbox-tooltip">
                      {detection.defect_class} • {(detection.confidence * 100).toFixed(0)}%
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
      <div className="bbox-controls">
        <button
          type="button"
          className={`bbox-toggle ${!showAnnotated ? 'active' : ''}`}
          onClick={() => setShowAnnotated(false)}
        >
          Raw
        </button>
        <button
          type="button"
          className={`bbox-toggle ${showAnnotated ? 'active' : ''}`}
          onClick={() => setShowAnnotated(true)}
        >
          Annotated
        </button>
      </div>
    </>
  );
};
