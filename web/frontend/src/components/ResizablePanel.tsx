import { useState, useRef, useEffect } from "react";

interface ResizablePanelProps {
  children: [React.ReactNode, React.ReactNode];
  defaultRightWidth?: number;
  minRightWidth?: number;
  maxRightWidth?: number;
  storageKey?: string;
}

const STORAGE_KEY_PREFIX = "resizable-panel-width-";

/**
 * ResizablePanel creates a two-column layout with a draggable divider
 * Left panel fills remaining space, right panel has configurable width
 * Width preference is persisted to localStorage
 */
export function ResizablePanel({
  children,
  defaultRightWidth = 400,
  minRightWidth = 300,
  maxRightWidth = 800,
  storageKey = "default",
}: ResizablePanelProps) {
  // Try to load saved width from localStorage
  const getInitialWidth = () => {
    try {
      const saved = localStorage.getItem(`${STORAGE_KEY_PREFIX}${storageKey}`);
      if (saved) {
        const parsed = parseInt(saved, 10);
        if (
          !isNaN(parsed) &&
          parsed >= minRightWidth &&
          parsed <= maxRightWidth
        ) {
          return parsed;
        }
      }
    } catch (e) {
      // localStorage might not be available
      console.warn("Failed to load panel width from localStorage:", e);
    }
    return defaultRightWidth;
  };

  const [rightWidth, setRightWidth] = useState(getInitialWidth);
  const [isDragging, setIsDragging] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  // Save width to localStorage whenever it changes
  useEffect(() => {
    try {
      localStorage.setItem(
        `${STORAGE_KEY_PREFIX}${storageKey}`,
        rightWidth.toString(),
      );
    } catch (e) {
      // localStorage might not be available
      console.warn("Failed to save panel width to localStorage:", e);
    }
  }, [rightWidth, storageKey]);

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef.current) return;

      const containerRect = containerRef.current.getBoundingClientRect();
      const newRightWidth = containerRect.right - e.clientX;

      // Clamp width between min and max
      const clampedWidth = Math.max(
        minRightWidth,
        Math.min(maxRightWidth, newRightWidth),
      );

      setRightWidth(clampedWidth);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    document.addEventListener("mousemove", handleMouseMove);
    document.addEventListener("mouseup", handleMouseUp);

    return () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };
  }, [isDragging, minRightWidth, maxRightWidth]);

  const handleMouseDown = () => {
    setIsDragging(true);
  };

  return (
    <div
      ref={containerRef}
      className="flex flex-1 gap-0 overflow-hidden h-full"
    >
      {/* Left panel (map) - fills remaining space */}
      <div className="flex-1 min-w-0 h-full">{children[0]}</div>

      {/* Resize handle */}
      <div
        data-testid="resizable-panel-handle"
        className={`w-1 h-full cursor-col-resize hover:bg-primary-500 transition-colors relative ${
          isDragging ? "bg-primary-500" : "bg-gray-600"
        }`}
        onMouseDown={handleMouseDown}
      >
        {/* Invisible wider hit target for easier grabbing */}
        <div className="absolute inset-0 -left-2 -right-2" />
      </div>

      {/* Right panel (controls/metrics) - fixed width */}
      <div
        data-testid="resizable-panel-right"
        data-width={rightWidth}
        style={{ width: `${rightWidth}px` }}
        className="flex-shrink-0 h-full"
      >
        {children[1]}
      </div>
    </div>
  );
}
