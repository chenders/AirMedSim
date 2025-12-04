import { useState, useRef, useEffect } from "react";
import { useIsMobile } from "../hooks/useIsMobile";

interface ResizablePanelProps {
  children: [React.ReactNode, React.ReactNode];
  defaultRightWidth?: number;
  minRightWidth?: number;
  maxRightWidth?: number;
  storageKey?: string;
  mobileExpandedDefault?: boolean;
}

const STORAGE_KEY_PREFIX = "resizable-panel-width-";

/**
 * ResizablePanel creates a two-column layout with a draggable divider
 * Left panel fills remaining space, right panel has configurable width
 * Width preference is persisted to localStorage
 *
 * On mobile, switches to a stacked layout with an expandable bottom panel
 */
export function ResizablePanel({
  children,
  defaultRightWidth = 400,
  minRightWidth = 300,
  maxRightWidth = 800,
  storageKey = "default",
  mobileExpandedDefault = false,
}: ResizablePanelProps) {
  const isMobile = useIsMobile();
  const [isExpanded, setIsExpanded] = useState(mobileExpandedDefault);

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

  // Mobile layout: stacked with expandable bottom panel
  if (isMobile) {
    return (
      <div
        ref={containerRef}
        className="flex flex-col flex-1 overflow-hidden h-full relative"
      >
        {/* Top panel (map) - takes most of the space */}
        <div className={`flex-1 min-h-0 ${isExpanded ? "h-[40vh]" : "h-full"}`}>
          {children[0]}
        </div>

        {/* Mobile expand/collapse toggle */}
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          aria-label={isExpanded ? "Hide control panel" : "Show control panel"}
          aria-expanded={isExpanded}
          className="w-full py-2 bg-gray-700 border-t border-gray-600 flex items-center justify-center gap-2 text-gray-300 hover:bg-gray-600 transition-colors min-h-[44px]"
          data-testid="mobile-panel-toggle"
        >
          <span className="text-sm font-medium">
            {isExpanded ? "Hide Panel" : "Show Panel"}
          </span>
          <svg
            className={`w-4 h-4 transition-transform ${isExpanded ? "rotate-180" : ""}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M5 15l7-7 7 7"
            />
          </svg>
        </button>

        {/* Bottom panel (controls/metrics) - expandable */}
        <div
          data-testid="resizable-panel-right"
          className={`overflow-y-auto overflow-x-hidden transition-all motion-reduce:transition-none duration-300 ease-in-out ${
            isExpanded ? "h-[50vh] opacity-100" : "h-0 opacity-0"
          }`}
        >
          {children[1]}
        </div>
      </div>
    );
  }

  // Desktop layout: side-by-side with resizable divider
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
