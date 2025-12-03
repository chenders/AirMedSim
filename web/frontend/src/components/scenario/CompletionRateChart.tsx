/**
 * Completion Rate Bar Chart for scenario comparison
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
  name: string;
  shortName: string;
  completionRate: number;
  color: string;
}

interface CompletionRateChartProps {
  data: ComparisonDataPoint[];
}

export function CompletionRateChart({ data }: CompletionRateChartProps) {
  return (
    <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
      <h3 className="text-lg font-semibold text-gray-200 mb-4">
        Completion Rate Comparison
      </h3>
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
          <XAxis dataKey="shortName" stroke="#9ca3af" />
          <YAxis stroke="#9ca3af" domain={[0, 100]} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1f2937",
              border: "1px solid #4b5563",
              borderRadius: "6px",
            }}
            formatter={(value: number) => [`${value}%`, "Completion Rate"]}
          />
          <Bar
            dataKey="completionRate"
            name="Completion Rate"
            radius={[4, 4, 0, 0]}
          >
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
