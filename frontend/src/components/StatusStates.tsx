import React from "react";
import { AlertCircle, CheckCircle2, Inbox } from "lucide-react";

export const LoadingSkeleton: React.FC<{ rows?: number }> = ({ rows = 3 }) => (
  <div className="space-y-3 animate-pulse">
    {Array.from({ length: rows }).map((_, i) => (
      <div key={i} className="h-20 rounded-xl bg-[#ECEAE4]" />
    ))}
  </div>
);

export const ErrorBanner: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 flex items-start justify-between gap-3">
    <div className="flex items-start gap-2.5">
      <AlertCircle className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
    {onRetry && (
      <button onClick={onRetry} className="text-xs font-semibold underline shrink-0">
        Retry
      </button>
    )}
  </div>
);

export const SuccessBanner: React.FC<{ message: string }> = ({ message }) => (
  <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800 flex items-center gap-2.5">
    <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
    <span>{message}</span>
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="mw-card p-8 text-center">
    <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-[#F7F6F3] text-[#5C616B]">
      <Inbox className="w-5 h-5" />
    </div>
    <h3 className="text-base font-semibold text-[#181A1F]">{title}</h3>
    <p className="mt-1 text-sm text-[#5C616B] max-w-md mx-auto">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);
