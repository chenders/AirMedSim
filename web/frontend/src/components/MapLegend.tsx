import { useState } from "react";

/**
 * MapLegend displays the meaning of ambulance colors and icons
 */
export function MapLegend() {
  const [isExpanded, setIsExpanded] = useState(true);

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

  const vehicleTypes = [
    { icon: "🚁", label: "Helicopter", description: "Rotor-wing (135 mph)" },
    { icon: "✈️", label: "Fixed Wing", description: "King Air (280 mph)" },
    { icon: "🚑", label: "CCT/ALS", description: "Critical Care / Advanced" },
    { icon: "🚐", label: "BLS", description: "Basic Life Support" },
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
    <div className="bg-gray-700/50 rounded-lg p-3 border border-gray-600">
      <button
        className="flex items-center justify-between w-full text-left text-sm font-medium text-gray-200 hover:text-white"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <span>🗺️ Map Legend</span>
        <span className="text-gray-400">{isExpanded ? "▼" : "▶"}</span>
      </button>

      {isExpanded && (
        <div className="mt-3 space-y-4">
          {/* Ambulance Status Colors */}
          <div>
            <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
              Ambulance Status
            </h4>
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
          </div>

          {/* Vehicle Type Icons */}
          <div>
            <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
              Vehicle Types
            </h4>
            <div className="space-y-1.5">
              {vehicleTypes.map(({ icon, label, description }) => (
                <div key={label} className="flex items-center gap-2">
                  <span className="text-base w-5 text-center">{icon}</span>
                  <span className="text-xs text-gray-200 font-medium">
                    {label}
                  </span>
                  <span className="text-[10px] text-gray-400">
                    {description}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Hospital Markers */}
          <div>
            <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
              Hospital Markers
            </h4>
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
          </div>
        </div>
      )}
    </div>
  );
}
