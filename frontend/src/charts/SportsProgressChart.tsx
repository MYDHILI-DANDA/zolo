import React from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export const SportsProgressChart: React.FC<{
  data: Array<Record<string, any>>;
  metricKey: string;
  metricLabel: string;
}> = ({ data, metricKey, metricLabel }) => {
  if (!data || data.length === 0) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-[#6A6F78]">
        No compatible sessions recorded yet for this chart.
      </div>
    );
  }
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E5E2DC" />
          <XAxis dataKey="date" tick={{ fontSize: 12, fill: "#5C616B" }} />
          <YAxis tick={{ fontSize: 12, fill: "#5C616B" }} />
          <Tooltip />
          <Legend />
          <Line
            type="monotone"
            dataKey={metricKey}
            name={metricLabel}
            stroke="#EA580C"
            strokeWidth={2.5}
            dot={{ r: 4 }}
          />
          <Line
            type="monotone"
            dataKey="quality_score"
            name="Pose Quality (%)"
            stroke="#181A1F"
            strokeWidth={2}
            dot={{ r: 3 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};
