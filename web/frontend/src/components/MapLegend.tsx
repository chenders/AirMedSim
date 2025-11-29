import { useState, useEffect } from "react";

/**
 * Mini SVG icons for the legend - simplified versions of the map icons
 */
const HelicopterLegendIcon = ({ color }: { color: string }) => (
  <svg width="30" height="30" viewBox="0 0 32 32" fill="none">
    {/* Main rotor disc */}
    <ellipse cx="12" cy="16" rx="8" ry="8" fill={color} opacity="0.3" />
    {/* Rotor blades */}
    <line x1="4" y1="16" x2="20" y2="16" stroke={color} strokeWidth="2" />
    <line x1="12" y1="8" x2="12" y2="24" stroke={color} strokeWidth="2" />
    {/* Fuselage */}
    <ellipse
      cx="13"
      cy="16"
      rx="5"
      ry="3"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Tail boom */}
    <rect x="18" y="15" width="8" height="2" fill={color} />
    {/* Tail fin */}
    <path d="M25 15 L28 12 L28 20 L25 17 Z" fill={color} />
  </svg>
);

const FixedWingLegendIcon = ({ color }: { color: string }) => (
  <svg width="30" height="30" viewBox="0 0 32 32" fill="none">
    {/* Simplified airplane silhouette */}
    <path
      d={`
        M 28 16
        L 24 14.5
        L 18 14.5
        L 16 8
        L 14 8
        L 15 14.5
        L 8 14.5
        L 6 12
        L 4 12
        L 5 14.5
        L 3 14.5
        L 3 17.5
        L 5 17.5
        L 4 20
        L 6 20
        L 8 17.5
        L 15 17.5
        L 14 24
        L 16 24
        L 18 17.5
        L 24 17.5
        L 28 16
        Z
      `}
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
  </svg>
);

const AmbulanceLegendIcon = ({ color }: { color: string }) => (
  <svg width="30" height="30" viewBox="0 0 32 32" fill="none">
    {/* Main body */}
    <rect
      x="3"
      y="10"
      width="20"
      height="12"
      rx="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Cab */}
    <path
      d="M23 12 L27 12 Q28 12, 28 13 L28 19 Q28 20, 27 20 L23 20 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Windshield */}
    <rect
      x="24"
      y="13"
      width="3"
      height="6"
      rx="1"
      fill="#87CEEB"
      opacity="0.8"
    />
    {/* Medical cross */}
    <rect x="9" y="14.5" width="6" height="3" fill="white" />
    <rect x="11" y="12.5" width="2" height="7" fill="white" />
    {/* Wheels */}
    <ellipse cx="8" cy="9" rx="2" ry="1.5" fill="#222" />
    <ellipse cx="8" cy="23" rx="2" ry="1.5" fill="#222" />
    <ellipse cx="19" cy="9" rx="2" ry="1.5" fill="#222" />
    <ellipse cx="19" cy="23" rx="2" ry="1.5" fill="#222" />
  </svg>
);

const VanLegendIcon = ({ color }: { color: string }) => (
  <svg width="30" height="30" viewBox="0 0 32 32" fill="none">
    {/* Main body */}
    <rect
      x="3"
      y="11"
      width="18"
      height="10"
      rx="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Cab */}
    <path
      d="M21 13 L25 13 Q26 13, 26 14 L26 18 Q26 19, 25 19 L21 19 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Windshield */}
    <rect
      x="22"
      y="14"
      width="3"
      height="4"
      rx="0.5"
      fill="#87CEEB"
      opacity="0.8"
    />
    {/* Wheels */}
    <ellipse cx="8" cy="10" rx="2" ry="1.5" fill="#222" />
    <ellipse cx="8" cy="22" rx="2" ry="1.5" fill="#222" />
    <ellipse cx="17" cy="10" rx="2" ry="1.5" fill="#222" />
    <ellipse cx="17" cy="22" rx="2" ry="1.5" fill="#222" />
  </svg>
);

/**
 * Collapsible section component for legend subsections
 */
interface CollapsibleSectionProps {
  title: string;
  defaultExpanded?: boolean;
  showHighlight?: boolean;
  onExpand?: () => void;
  children: React.ReactNode;
}

function CollapsibleSection({
  title,
  defaultExpanded = true,
  showHighlight = false,
  onExpand,
  children,
}: CollapsibleSectionProps) {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);

  return (
    <div
      className={`transition-all duration-300 ${
        showHighlight && !isExpanded ? "bg-blue-500/10 rounded" : ""
      }`}
    >
      <button
        className="flex items-center justify-between w-full text-left text-xs font-semibold text-gray-400 uppercase tracking-wide hover:text-gray-200 py-1"
        onClick={() => {
          const newExpanded = !isExpanded;
          setIsExpanded(newExpanded);
          if (newExpanded && onExpand) {
            onExpand();
          }
        }}
      >
        <span>{title}</span>
        <span className="text-[10px]">{isExpanded ? "▼" : "▶"}</span>
      </button>
      {isExpanded && <div className="mt-1">{children}</div>}
    </div>
  );
}

interface MapLegendProps {
  /** Whether the legend starts expanded. Defaults to true. */
  defaultExpanded?: boolean;
}

/**
 * MapLegend displays the meaning of ambulance colors and icons
 * Contains 3 collapsible sections: Ambulance Status, Vehicle Types, Hospital Markers
 */
export function MapLegend({ defaultExpanded = true }: MapLegendProps) {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);
  const [showHighlight, setShowHighlight] = useState(!defaultExpanded);

  // Clear highlight animation after 2 pulses (about 2 seconds)
  useEffect(() => {
    if (showHighlight) {
      const timer = setTimeout(() => setShowHighlight(false), 2000);
      return () => clearTimeout(timer);
    }
  }, [showHighlight]);

  const statusColors = [
    { color: "#90CAF9", label: "Idle", description: "At base, available" },
    {
      color: "#FFD54F",
      label: "En Route",
      description: "Traveling to patient",
    },
    { color: "#81C784", label: "At Scene", description: "Loading patient" },
    {
      color: "#E57373",
      label: "Transporting",
      description: "Patient in vehicle",
    },
    {
      color: "#BA68C8",
      label: "At Hospital",
      description: "Delivering patient",
    },
    { color: "#B0BEC5", label: "Returning", description: "Back to base" },
  ];

  // Vehicle types with SVG icon components
  const vehicleTypes = [
    {
      Icon: HelicopterLegendIcon,
      label: "Helicopter",
      description: "Rotor-wing (135 mph)",
    },
    {
      Icon: FixedWingLegendIcon,
      label: "Fixed Wing",
      description: "King Air (280 mph)",
    },
    {
      Icon: AmbulanceLegendIcon,
      label: "CCT/ALS",
      description: "Critical Care / Advanced",
    },
    { Icon: VanLegendIcon, label: "BLS", description: "Basic Life Support" },
  ];

  const hospitalColors = [
    { color: "#ef4444", label: "Acute Care", description: "Major hospitals" },
    {
      color: "#3b82f6",
      label: "Critical Access",
      description: "Rural hospitals",
    },
    { color: "#10b981", label: "Veterans", description: "VA facilities" },
    { color: "#8b5cf6", label: "Other", description: "Specialty facilities" },
  ];

  return (
    <div className="relative">
      {/* Shiny border animation overlay */}
      {showHighlight && (
        <div
          className="absolute -inset-[2px] rounded-lg overflow-hidden"
          style={{
            background: `conic-gradient(from var(--angle, 0deg), transparent 0deg, #3b82f6 30deg, #60a5fa 60deg, transparent 90deg)`,
            animation: "spin-border 1s linear 2",
          }}
        />
      )}
      <div
        className={`relative bg-gray-700/50 rounded-lg p-3 border transition-all duration-300 ${
          showHighlight ? "border-transparent" : "border-gray-600"
        }`}
      >
        <button
          className="flex items-center justify-between w-full text-left text-sm font-medium text-gray-200 hover:text-white"
          onClick={() => {
            setIsExpanded(!isExpanded);
            setShowHighlight(false); // Stop highlight when clicked
          }}
        >
          <span>🗺️ Map Legend</span>
          <span className="text-gray-400">{isExpanded ? "▼" : "▶"}</span>
        </button>

        {isExpanded && (
          <div className="mt-3 space-y-3">
            {/* Ambulance Status Colors - expanded by default */}
            <CollapsibleSection title="Ambulance Status" defaultExpanded={true}>
              <div className="grid grid-cols-2 gap-2">
                {statusColors.map(({ color, label, description }) => (
                  <div key={label} className="flex items-start gap-2">
                    <div
                      className="w-4 h-4 rounded-md border border-white/30 flex-shrink-0 mt-0.5"
                      style={{ backgroundColor: color }}
                    />
                    <div className="min-w-0 flex flex-col">
                      <span className="text-xs text-gray-200 font-semibold">
                        {label}
                      </span>
                      <span className="text-[10px] text-gray-400 leading-tight">
                        {description}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </CollapsibleSection>

            {/* Vehicle Type Icons - collapsed by default */}
            <CollapsibleSection
              title="Vehicle Types"
              defaultExpanded={false}
              showHighlight={showHighlight}
            >
              <div className="space-y-1.5">
                {vehicleTypes.map(({ Icon, label, description }) => (
                  <div key={label} className="flex items-center gap-2">
                    <div className="w-8 flex-shrink-0">
                      <Icon color="#64B5F6" />
                    </div>
                    <span className="text-xs text-gray-200 font-medium">
                      {label}
                    </span>
                    <span className="text-[10px] text-gray-400">
                      {description}
                    </span>
                  </div>
                ))}
                {/* 911 Badge indicator */}
                <div className="flex items-center gap-2 pt-1 border-t border-gray-600/50 mt-1">
                  <div className="w-8 flex-shrink-0 flex justify-center">
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-black text-white bg-black border border-white shadow-md">
                      911
                    </span>
                  </div>
                  <span className="text-xs text-gray-200 font-medium">
                    Dual-Use
                  </span>
                  <span className="text-[10px] text-gray-400">
                    Also responds to 911
                  </span>
                </div>
              </div>
            </CollapsibleSection>

            {/* Hospital Markers - collapsed by default */}
            <CollapsibleSection
              title="Hospital Markers"
              defaultExpanded={false}
              showHighlight={showHighlight}
            >
              <div className="grid grid-cols-2 gap-1.5">
                {hospitalColors.map(({ color, label, description }) => (
                  <div
                    key={label}
                    className="flex items-center gap-2"
                    title={description}
                  >
                    <div
                      className="w-3 h-3 rounded-full border-2 border-white flex-shrink-0"
                      style={{ backgroundColor: color }}
                    />
                    <div className="min-w-0">
                      <span className="text-xs text-gray-200 font-medium">
                        {label}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </CollapsibleSection>
          </div>
        )}
      </div>
    </div>
  );
}
