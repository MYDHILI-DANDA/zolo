import React from "react";

type BadgeTone = "neutral" | "coral" | "success" | "warning" | "danger" | "dark";

const TONE_MAP: Record<BadgeTone, string> = {
  neutral: "bg-[#ECEAE4] text-[#343942]",
  coral: "bg-[#FFF5F0] text-[#C2410C] border border-[#FED7AA]",
  success: "bg-emerald-50 text-emerald-800 border border-emerald-200",
  warning: "bg-amber-50 text-amber-800 border border-amber-200",
  danger: "bg-red-50 text-red-800 border border-red-200",
  dark: "bg-[#181A1F] text-white",
};

export const Badge: React.FC<{ children: React.ReactNode; tone?: BadgeTone }> = ({
  children,
  tone = "neutral",
}) => (
  <span
    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${TONE_MAP[tone]}`}
  >
    {children}
  </span>
);
