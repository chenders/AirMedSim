import { useState, useRef, useEffect } from 'react';

interface ResizablePanelProps {
  children: [React.ReactNode, React.ReactNode];
  defaultRightWidth?: number;
  minRightWidth?: number;
  maxRightWidth?: number;
}

/**
 * ResizablePanel creates a two-column layout with a draggable divider
 * Left panel fills remaining space, right panel has configurable width
 */
export function ResizablePanel({
  children,
  defaultRightWidth = 400,
  minRightWidth = 300,
  maxRightWidth = 800
}: ResizablePanelProps) {
  const [rightWidth, setRightWidth] = useState(defaultRightWidth);
  const [isDragging, setIsDragging] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef.current) return;

      const containerRect = containerRef.current.getBoundingClientRect();
      const newRightWidth = containerRect.right - e.clientX;

      // Clamp width between min and max
      const clampedWidth = Math.max(
        minRightWidth,
        Math.min(maxRightWidth, newRightWidth)
      );

      setRightWidth(clampedWidth);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, minRightWidth, maxRightWidth]);

  const handleMouseDown = () => {
    setIsDragging(true);
  };

  return (
    <div ref={containerRef} className="flex flex-1 gap-0 overflow-hidden">
      {/* Left panel (map) - fills remaining space */}
      <div className="flex-1 min-w-0">
        {children[0]}
      </div>

      {/* Resize handle */}
      <div
        className={`w-1 cursor-col-resize hover:bg-primary-500 transition-colors relative ${
          isDragging ? 'bg-primary-500' : 'bg-gray-300'
        }`}
        onMouseDown={handleMouseDown}
      >
        {/* Invisible wider hit target for easier grabbing */}
        <div className="absolute inset-0 -left-2 -right-2" />
      </div>

      {/* Right panel (controls/metrics) - fixed width */}
      <div
        style={{ width: `${rightWidth}px` }}
        className="flex-shrink-0"
      >
        {children[1]}
      </div>
    </div>
  );
}
