/**
 * Timing Metrics Bar Chart for scenario comparison
 */

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { formatDuration } from "../../utils/formatters";

interface ComparisonDataPoint {
  shortName: string;
  avgWaitTime: number;
  avgTransportTime: number;
}

interface TimingComparisonChartProps {
  data: ComparisonDataPoint[];
}

export function TimingComparisonChart({ data }: TimingComparisonChartProps) {
  return (
    <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
      <h3 className="text-lg font-semibold text-gray-200 mb-4">
        Timing Metrics
      </h3>
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
          <XAxis dataKey="shortName" stroke="#9ca3af" />
          <YAxis stroke="#9ca3af" tickFormatter={(v) => `${v}h`} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1f2937",
              border: "1px solid #4b5563",
              borderRadius: "6px",
            }}
            formatter={(value: number) => [formatDuration(value), ""]}
          />
          <Legend />
          <Bar
            dataKey="avgWaitTime"
            name="Avg Wait"
            fill="#eab308"
            radius={[4, 4, 0, 0]}
          />
          <Bar
            dataKey="avgTransportTime"
            name="Avg Transport"
            fill="#06b6d4"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
