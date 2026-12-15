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

export const InfantGrowthChart: React.FC<{
  records: Array<{
    measured_date: string;
    weight_kg?: number | null;
    length_cm?: number | null;
    head_circumference_cm?: number | null;
  }>;
}> = ({ records }) => {
  if (!records || records.length === 0) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-[#6A6F78]">
        No growth measurements logged yet.
      </div>
    );
  }
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={records} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E5E2DC" />
          <XAxis dataKey="measured_date" tick={{ fontSize: 12, fill: "#5C616B" }} />
          <YAxis yAxisId="left" tick={{ fontSize: 12, fill: "#5C616B" }} />
          <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 12, fill: "#5C616B" }} />
          <Tooltip />
          <Legend />
          <Line
            yAxisId="left"
            type="monotone"
            dataKey="weight_kg"
            name="Weight (kg)"
            stroke="#EA580C"
            strokeWidth={2.5}
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="length_cm"
            name="Length (cm)"
            stroke="#181A1F"
            strokeWidth={2}
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="head_circumference_cm"
            name="Head Circ. (cm)"
            stroke="#64748B"
            strokeWidth={2}
            strokeDasharray="4 4"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};
