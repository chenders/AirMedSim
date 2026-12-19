/**
 * Simulation Parameters Tab - Display calibration parameters derived from real data
 */

import { useState } from "react";
import { useCalibrationParams } from "../../hooks/useFR24Analytics";
import yaml from "js-yaml";

function ParamCard({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
      <h3 className="text-md font-semibold text-gray-100 mb-3">{title}</h3>
      {children}
    </div>
  );
}

function ParamRow({
  label,
  value,
  unit,
}: {
  label: string;
  value: string | number;
  unit?: string;
}) {
  return (
    <div className="flex justify-between items-center py-1.5 border-b border-gray-700/50 last:border-0">
      <span className="text-sm text-gray-400">{label}</span>
      <span className="text-sm font-medium text-gray-100">
        {typeof value === "number" ? value.toLocaleString() : value}
        {unit && <span className="text-gray-500 ml-1">{unit}</span>}
      </span>
    </div>
  );
}

export function SimulationParameters() {
  const { data: params, isLoading, error } = useCalibrationParams();
  const [copied, setCopied] = useState(false);
  const [format, setFormat] = useState<"yaml" | "json">("yaml");

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading calibration parameters...</div>
      </div>
    );
  }

  if (error || !params) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-red-400">Failed to load calibration parameters</div>
      </div>
    );
  }

  const configString =
    format === "yaml"
      ? yaml.dump(params, { indent: 2, lineWidth: 80 })
      : JSON.stringify(params, null, 2);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(configString);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      console.error("Failed to copy");
    }
  };

  return (
    <div className="space-y-6" data-testid="simulation-parameters">
      {/* Header */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-lg font-bold text-gray-100">
            Simulation Calibration Parameters
          </h2>
          <div className="flex items-center gap-2">
            <span className="text-sm text-gray-400">
              Based on {params.utilization.sample_size.toLocaleString()} flights
            </span>
          </div>
        </div>
        <p className="text-sm text-gray-400">
          These parameters are derived from real FlightRadar24 flight data and
          can be used to calibrate the simulation engine for realistic air
          ambulance operations.
        </p>
      </div>

      {/* Parameter Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {/* Flight Duration */}
        <ParamCard title="Flight Duration">
          <ParamRow
            label="Distribution"
            value={params.flight_duration.distribution}
          />
          <ParamRow
            label="Mean"
            value={params.flight_duration.mean_minutes}
            unit="min"
          />
          <ParamRow
            label="Median"
            value={params.flight_duration.median_minutes}
            unit="min"
          />
          <ParamRow
            label="Std Dev"
            value={params.flight_duration.std_dev_minutes}
            unit="min"
          />
          <ParamRow
            label="Min"
            value={params.flight_duration.min_minutes}
            unit="min"
          />
          <ParamRow
            label="Max"
            value={params.flight_duration.max_minutes}
            unit="min"
          />
        </ParamCard>

        {/* Flight Speed */}
        <ParamCard title="Flight Speed">
          <ParamRow
            label="Cruise Speed"
            value={params.flight_speed.cruise_speed_kts}
            unit="kts"
          />
          <ParamRow
            label="Min Speed"
            value={params.flight_speed.min_speed_kts}
            unit="kts"
          />
          <ParamRow
            label="Max Speed"
            value={params.flight_speed.max_speed_kts}
            unit="kts"
          />
          <ParamRow
            label="Takeoff/Landing"
            value={params.flight_speed.takeoff_landing_speed_kts}
            unit="kts"
          />
        </ParamCard>

        {/* Altitude */}
        <ParamCard title="Altitude">
          <ParamRow
            label="Cruise Altitude"
            value={params.altitude.cruise_altitude_ft}
            unit="ft"
          />
          <ParamRow
            label="Min Altitude"
            value={params.altitude.min_altitude_ft}
            unit="ft"
          />
          <ParamRow
            label="Max Altitude"
            value={params.altitude.max_altitude_ft}
            unit="ft"
          />
          <ParamRow
            label="Climb Rate"
            value={params.altitude.climb_rate_fpm}
            unit="fpm"
          />
          <ParamRow
            label="Descent Rate"
            value={params.altitude.descent_rate_fpm}
            unit="fpm"
          />
        </ParamCard>

        {/* Operations */}
        <ParamCard title="Operations">
          <ParamRow
            label="Peak Hours (UTC)"
            value={params.operations.peak_hours_utc.join(", ")}
          />
          <ParamRow
            label="Off-Peak Multiplier"
            value={params.operations.off_peak_multiplier}
          />
          <ParamRow
            label="Weekend Multiplier"
            value={params.operations.weekend_multiplier}
          />
        </ParamCard>

        {/* Utilization */}
        <ParamCard title="Utilization">
          <ParamRow
            label="Avg Flights/Day"
            value={params.utilization.avg_flights_per_day}
          />
          <ParamRow
            label="Max Flights/Day"
            value={params.utilization.max_flights_per_day}
          />
          <ParamRow
            label="Sample Size"
            value={params.utilization.sample_size}
            unit="flights"
          />
          <ParamRow
            label="Aircraft Count"
            value={params.utilization.aircraft_count}
          />
          <ParamRow
            label="Date Range"
            value={params.utilization.date_range_days}
            unit="days"
          />
        </ParamCard>
      </div>

      {/* Config Export */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-100">
            Export Configuration
          </h3>
          <div className="flex items-center gap-2">
            <div className="flex rounded-lg overflow-hidden border border-gray-600">
              <button
                onClick={() => setFormat("yaml")}
                className={`px-3 py-1 text-sm ${
                  format === "yaml"
                    ? "bg-primary-600 text-white"
                    : "bg-gray-700 text-gray-300 hover:bg-gray-600"
                }`}
              >
                YAML
              </button>
              <button
                onClick={() => setFormat("json")}
                className={`px-3 py-1 text-sm ${
                  format === "json"
                    ? "bg-primary-600 text-white"
                    : "bg-gray-700 text-gray-300 hover:bg-gray-600"
                }`}
              >
                JSON
              </button>
            </div>
            <button
              onClick={handleCopy}
              className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                copied
                  ? "bg-green-600 text-white"
                  : "bg-gray-700 text-gray-300 hover:bg-gray-600"
              }`}
            >
              {copied ? "Copied!" : "Copy"}
            </button>
          </div>
        </div>
        <pre className="bg-gray-900 rounded-lg p-4 overflow-x-auto text-sm text-gray-300 font-mono max-h-96">
          {configString}
        </pre>
      </div>

      {/* Usage Instructions */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-3">
          Usage Instructions
        </h3>
        <div className="prose prose-invert prose-sm max-w-none">
          <ol className="list-decimal list-inside space-y-2 text-gray-300">
            <li>
              Copy the configuration above using the "Copy" button
            </li>
            <li>
              Paste into your simulation configuration file (e.g.,{" "}
              <code className="bg-gray-900 px-1 rounded">
                config/simulation_config.yaml
              </code>
              )
            </li>
            <li>
              These values are derived from {params.utilization.sample_size.toLocaleString()}{" "}
              real air ambulance flights over {params.utilization.date_range_days} days
            </li>
            <li>
              The flight duration follows a{" "}
              <strong>{params.flight_duration.distribution}</strong> distribution
              based on observed patterns
            </li>
          </ol>
        </div>
      </div>
    </div>
  );
}
