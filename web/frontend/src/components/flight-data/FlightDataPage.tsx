/**
 * Flight Data Page - Visualizes FR24 air ambulance flight data insights
 */

import { useNavigate, useParams, Link } from "react-router-dom";
import { FleetOverview } from "./FleetOverview";
import { FlightPatterns } from "./FlightPatterns";
import { GeographicCoverage } from "./GeographicCoverage";
import { SimulationParameters } from "./SimulationParameters";

type TabId = "fleet" | "patterns" | "coverage" | "calibration";

interface Tab {
  id: TabId;
  label: string;
  icon: string;
}

const tabs: Tab[] = [
  { id: "fleet", label: "Fleet Overview", icon: "helicopter" },
  { id: "patterns", label: "Flight Patterns", icon: "chart" },
  { id: "coverage", label: "Geographic Coverage", icon: "map" },
  { id: "calibration", label: "Simulation Parameters", icon: "settings" },
];

export function FlightDataPage() {
  const navigate = useNavigate();
  const { tab } = useParams<{ tab?: string }>();
  const activeTab: TabId = (tab as TabId) || "fleet";

  const renderTabContent = () => {
    switch (activeTab) {
      case "fleet":
        return <FleetOverview />;
      case "patterns":
        return <FlightPatterns />;
      case "coverage":
        return <GeographicCoverage />;
      case "calibration":
        return <SimulationParameters />;
      default:
        return <FleetOverview />;
    }
  };

  return (
    <div
      className="flex flex-col h-screen bg-gray-900"
      data-testid="flight-data-page"
    >
      {/* Header */}
      <header className="bg-gradient-to-r from-gray-800 to-gray-900 text-white px-4 md:px-6 py-2 shadow-lg border-b border-gray-700">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link
              to="/map"
              className="text-gray-400 hover:text-white transition-colors"
              data-testid="back-link"
            >
              <svg
                className="w-5 h-5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M10 19l-7-7m0 0l7-7m-7 7h18"
                />
              </svg>
            </Link>
            <h1 className="text-base md:text-lg font-bold truncate">
              FR24 Flight Data Insights
            </h1>
          </div>
        </div>
      </header>

      {/* Tab Navigation */}
      <div className="bg-gray-800 border-b border-gray-700 px-4 overflow-x-auto">
        <div className="flex gap-1 py-2 min-w-max">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() =>
                navigate(t.id === "fleet" ? "/flight-data" : `/flight-data/${t.id}`)
              }
              data-testid={`tab-${t.id}`}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                activeTab === t.id
                  ? "bg-primary-600 text-white"
                  : "text-gray-400 hover:text-white hover:bg-gray-700"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-4 md:p-6">
        {renderTabContent()}
      </div>
    </div>
  );
}
