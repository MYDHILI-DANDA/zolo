import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCheck } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

interface NotificationItem {
  id: number;
  module: string;
  category: string;
  title: string;
  message: string;
  link?: string | null;
  is_read: boolean;
  is_synthetic: boolean;
  created_at: string;
}

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<NotificationItem[]>("/notifications");
      setItems(res);
    } catch (e: any) {
      setError(e?.message || "Failed to load notifications.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: number) => {
    await api.post(`/notifications/${id}/read`);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const markAllRead = async () => {
    await api.post("/notifications/read-all");
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="max-w-3xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Notifications</h1>
          <p className="text-sm text-[#5C616B]">
            Assessment completions, physiotherapist feedback, clinician reviews, and follow-ups.
          </p>
        </div>
        {items.some((n) => !n.is_read) && (
          <button onClick={markAllRead} className="mw-btn-secondary">
            <CheckCheck className="w-4 h-4" /> Mark all read
          </button>
        )}
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}

      {items.length === 0 ? (
        <EmptyState title="No notifications" description="Alerts will appear here as you record sessions or receive reviews." />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`mw-card p-4 flex items-start justify-between gap-4 ${
                n.is_read ? "opacity-80" : "border-l-4 border-l-[#EA580C]"
              }`}
            >
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-semibold text-sm">{n.title}</span>
                  <Badge tone={n.module === "infant" ? "dark" : "coral"}>{n.module}</Badge>
                  {n.is_synthetic && <Badge>Synthetic Demo</Badge>}
                </div>
                <p className="mt-1 text-sm text-[#4B505A]">{n.message}</p>
                <div className="mt-2 flex items-center gap-4 text-xs text-[#6A6F78]">
                  <span>{new Date(n.created_at).toLocaleString()}</span>
                  {n.link && (
                    <Link to={n.link} className="font-semibold text-[#EA580C] hover:underline">
                      Open details →
                    </Link>
                  )}
                </div>
              </div>
              {!n.is_read && (
                <button onClick={() => markRead(n.id)} className="mw-btn-secondary py-1 px-2.5 text-xs shrink-0">
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
