/**
 * ScenariosPage - Main page for what-if scenario analysis
 * Combines ScenarioBuilder and ScenarioComparison components
 */

import { useState } from "react";
import { ScenarioBuilder } from "./ScenarioBuilder";
import { ScenarioComparison } from "./ScenarioComparison";

type ScenarioView = "builder" | "comparison";

export function ScenariosPage() {
  const [activeView, setActiveView] = useState<ScenarioView>("comparison");

  return (
    <div className="h-full overflow-y-auto">
      {/* Sub-navigation */}
      <div className="mb-6 flex items-center gap-4">
        <div className="flex bg-gray-700/50 rounded-lg p-1">
          <button
            onClick={() => setActiveView("comparison")}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeView === "comparison"
                ? "bg-primary-600 text-white"
                : "text-gray-300 hover:text-white hover:bg-gray-600"
            }`}
          >
            Compare Scenarios
          </button>
          <button
            onClick={() => setActiveView("builder")}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeView === "builder"
                ? "bg-primary-600 text-white"
                : "text-gray-300 hover:text-white hover:bg-gray-600"
            }`}
          >
            Scenario Builder
          </button>
        </div>
        <div className="text-sm text-gray-400">
          {activeView === "comparison"
            ? "Run and compare multiple scenarios with different configurations"
            : "Create and edit scenario configurations"}
        </div>
      </div>

      {/* Content */}
      {activeView === "comparison" && <ScenarioComparison />}
      {activeView === "builder" && (
        <ScenarioBuilder
          onScenarioCreated={() => {
            // Scenario created - could trigger refresh or navigation
          }}
          onScenarioSelected={() => {
            // Scenario selected - could trigger state update
          }}
        />
      )}
    </div>
  );
}
