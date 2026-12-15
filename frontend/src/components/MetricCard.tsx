import React from "react";

export const MetricCard: React.FC<{
  label: string;
  value: string | number;
  hint?: string;
  accent?: boolean;
}> = ({ label, value, hint, accent }) => (
  <div className={`mw-card p-4 ${accent ? "border-l-4 border-l-[#EA580C]" : ""}`}>
    <div className="text-xs font-medium uppercase tracking-wider text-[#6A6F78]">{label}</div>
    <div className="mt-1.5 text-2xl font-bold text-[#181A1F]">{value}</div>
    {hint && <div className="mt-1 text-xs text-[#6A6F78]">{hint}</div>}
  </div>
);
