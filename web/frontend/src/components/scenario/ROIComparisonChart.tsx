/**
 * ROI Comparison Bar Chart for scenario comparison
 */

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

interface ComparisonDataPoint {
  shortName: string;
  roi: number;
  color: string;
}

interface ROIComparisonChartProps {
  data: ComparisonDataPoint[];
}

export function ROIComparisonChart({ data }: ROIComparisonChartProps) {
  return (
    <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
      <h3 className="text-lg font-semibold text-gray-200 mb-4">
        ROI Comparison
      </h3>
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={data} layout="vertical">
          <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
          <XAxis
            type="number"
            stroke="#9ca3af"
            tickFormatter={(v) => `${v}%`}
          />
          <YAxis
            type="category"
            dataKey="shortName"
            stroke="#9ca3af"
            width={60}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1f2937",
              border: "1px solid #4b5563",
              borderRadius: "6px",
            }}
            formatter={(value: number) => [`${value.toFixed(1)}%`, "ROI"]}
          />
          <Bar dataKey="roi" name="ROI" radius={[0, 4, 4, 0]}>
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
