import { useState } from "react";

export type AmbulanceType =
  | "ground_bls"
  | "ground_als"
  | "ground_cct"
  | "air"
  | "air_fixed_wing";

interface AmbulanceFilterProps {
  visibleTypes: Set<AmbulanceType>;
  onToggle: (type: AmbulanceType) => void;
  /** Whether the filter starts expanded. Defaults to true. */
  defaultExpanded?: boolean;
}

const AMBULANCE_TYPES: {
  type: AmbulanceType;
  label: string;
  icon: string;
  description: string;
}[] = [
  { type: "air", label: "Helicopter", icon: "🚁", description: "Rotor-wing" },
  {
    type: "air_fixed_wing",
    label: "Fixed Wing",
    icon: "✈️",
    description: "Airplane",
  },
  {
    type: "ground_cct",
    label: "CCT",
    icon: "🚑",
    description: "Critical Care Transport",
  },
  {
    type: "ground_als",
    label: "ALS",
    icon: "🚑",
    description: "Advanced Life Support",
  },
  {
    type: "ground_bls",
    label: "BLS",
    icon: "🚐",
    description: "Basic Life Support",
  },
];

/**
 * AmbulanceFilter allows users to show/hide different ambulance types on the map
 */
export function AmbulanceFilter({
  visibleTypes,
  onToggle,
  defaultExpanded = true,
}: AmbulanceFilterProps) {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);

  return (
    <div className="bg-gray-700/50 rounded-lg p-3 border border-gray-600">
      <button
        className="flex items-center justify-between w-full text-left text-sm font-medium text-gray-200 hover:text-white"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <span>🚑 Ambulance Filters</span>
        <span className="text-gray-400">{isExpanded ? "▼" : "▶"}</span>
      </button>

      {isExpanded && (
        <div className="mt-3 space-y-2">
          {AMBULANCE_TYPES.map(({ type, label, icon, description }) => (
            <label
              key={type}
              className="flex items-center gap-2 cursor-pointer text-sm text-gray-300 hover:text-white"
            >
              <input
                type="checkbox"
                checked={visibleTypes.has(type)}
                onChange={() => onToggle(type)}
                className="w-4 h-4 rounded border-gray-500 bg-gray-600 text-blue-500 focus:ring-blue-500 focus:ring-offset-gray-800"
              />
              <span>{icon}</span>
              <span className="flex-1">
                <span className="font-medium">{label}</span>
                <span className="text-[10px] text-gray-400 ml-1">
                  ({description})
                </span>
              </span>
            </label>
          ))}
          <div className="pt-2 border-t border-gray-600 flex gap-2">
            <button
              className="text-xs text-blue-400 hover:text-blue-300"
              onClick={() =>
                AMBULANCE_TYPES.forEach(({ type }) => {
                  if (!visibleTypes.has(type)) onToggle(type);
                })
              }
            >
              Show All
            </button>
            <span className="text-gray-500">|</span>
            <button
              className="text-xs text-blue-400 hover:text-blue-300"
              onClick={() =>
                AMBULANCE_TYPES.forEach(({ type }) => {
                  if (visibleTypes.has(type)) onToggle(type);
                })
              }
            >
              Hide All
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
