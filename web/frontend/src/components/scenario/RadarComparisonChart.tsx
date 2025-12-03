/**
 * Radar Chart for multi-dimensional scenario comparison
 */

import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Legend,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { getChartColor } from "../../constants/colors";

export interface RadarDataPoint {
  metric: string;
  [key: string]: string | number;
}

interface RadarComparisonChartProps {
  data: RadarDataPoint[];
  runCount: number;
}

export function RadarComparisonChart({
  data,
  runCount,
}: RadarComparisonChartProps) {
  return (
    <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
      <h3 className="text-lg font-semibold text-gray-200 mb-4">
        Multi-Dimensional Comparison
      </h3>
      <ResponsiveContainer width="100%" height={250}>
        <RadarChart data={data}>
          <PolarGrid stroke="#4b5563" />
          <PolarAngleAxis
            dataKey="metric"
            stroke="#9ca3af"
            tick={{ fill: "#9ca3af", fontSize: 11 }}
          />
          <PolarRadiusAxis
            angle={30}
            domain={[0, 100]}
            stroke="#4b5563"
            tick={{ fill: "#6b7280", fontSize: 10 }}
          />
          {Array.from({ length: runCount }, (_, index) => (
            <Radar
              key={`run-${index}`}
              name={`Run ${index + 1}`}
              dataKey={`Run ${index + 1}`}
              stroke={getChartColor(index)}
              fill={getChartColor(index)}
              fillOpacity={0.2}
            />
          ))}
          <Legend />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1f2937",
              border: "1px solid #4b5563",
              borderRadius: "6px",
            }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
