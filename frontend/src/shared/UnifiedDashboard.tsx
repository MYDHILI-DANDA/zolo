import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Baby,
  Bell,
  Bot,
  ClipboardCheck,
  RefreshCw,
  Stethoscope,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useModule } from "../context/ModuleContext";
import { MetricCard } from "../components/MetricCard";
import { Badge } from "../components/Badge";
import { LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const UnifiedDashboard: React.FC = () => {
  const { user } = useAuth();
  const { setAssistantOpen } = useModule();
  const [loading, setLoading] = useState(true);
  const [sportsCount, setSportsCount] = useState<number>(0);
  const [sharedSportsCount, setSharedSportsCount] = useState<number>(0);
  const [infantCount, setInfantCount] = useState<number>(0);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [resetMessage, setResetMessage] = useState<string | null>(null);

  const role = user?.role;

  const loadSummary = async () => {
    setLoading(true);
    try {
      const notifs = await api.get<any[]>("/notifications");
      setNotifications(notifs.slice(0, 5));

      if (role === "sports_user" || role === "admin") {
        const s = await api.get<any[]>("/sports/sessions");
        setSportsCount(s.length);
      }
      if (role === "sports_physio" || role === "admin") {
        const sh = await api.get<any[]>("/sports/reviews/shared-sessions");
        setSharedSportsCount(sh.length);
      }
      if (role === "parent" || role === "infant_clinician" || role === "admin") {
        const inf = await api.get<any[]>("/infants");
        setInfantCount(inf.length);
      }
    } catch {
      // handled per card
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [role]);

  const handleResetDemo = async () => {
    const res = await api.post<{ message: string }>("/demo/reset");
    setResetMessage(res.message);
    await loadSummary();
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Welcome back, {user?.full_name}</h1>
          <p className="text-sm text-[#5C616B]">
            Role: <span className="font-medium text-[#181A1F]">{user?.role_display}</span> • Modules
            are strictly isolated for privacy and clinical safety.
          </p>
        </div>
        {(user?.is_demo || role === "admin") && (
          <button onClick={handleResetDemo} className="mw-btn-secondary">
            <RefreshCw className="w-4 h-4" /> Reset Synthetic Demo Data
          </button>
        )}
      </div>

      {resetMessage && <SuccessBanner message={resetMessage} />}

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {(role === "sports_user" || role === "admin") && (
          <MetricCard
            label="Sports Assessments"
            value={sportsCount}
            hint="Stored in Sports database module"
            accent
          />
        )}
        {(role === "sports_physio" || role === "admin") && (
          <MetricCard
            label="Shared Physio Sessions"
            value={sharedSportsCount}
            hint="Explicitly shared by athletes"
            accent
          />
        )}
        {(role === "parent" || role === "infant_clinician" || role === "admin") && (
          <MetricCard
            label="Authorized Infant Profiles"
            value={infantCount}
            hint="Isolated Infant Development module"
            accent
          />
        )}
        <MetricCard
          label="Unread Alerts"
          value={notifications.filter((n) => !n.is_read).length}
          hint="Database-backed notifications"
        />
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        {(role === "sports_user" || role === "sports_physio" || role === "admin") && (
          <div className="mw-card p-6 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <Badge tone="coral">Module A • Sports</Badge>
                <Activity className="w-5 h-5 text-[#EA580C]" />
              </div>
              <h2 className="mt-3 text-lg font-bold">Sports Movement Analysis</h2>
              <p className="mt-1.5 text-sm text-[#5C616B]">
                Run real camera Squat, Lunge, or Push-up pose assessments, review biomechanical
                measurements, or manage physiotherapist reviews.
              </p>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              {(role === "sports_user" || role === "admin") && (
                <Link to="/sports" className="mw-btn-primary">
                  Open Sports Dashboard <ArrowRight className="w-4 h-4" />
                </Link>
              )}
              {(role === "sports_physio" || role === "admin") && (
                <Link to="/sports/physio" className="mw-btn-dark">
                  <ClipboardCheck className="w-4 h-4" /> Open Physio Portal
                </Link>
              )}
            </div>
          </div>
        )}

        {(role === "parent" || role === "infant_clinician" || role === "admin") && (
          <div className="mw-card p-6 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <Badge tone="dark">Module B • Infant</Badge>
                <Baby className="w-5 h-5 text-[#EA580C]" />
              </div>
              <h2 className="mt-3 text-lg font-bold">Infant Development Monitoring</h2>
              <p className="mt-1.5 text-sm text-[#5C616B]">
                Manage infant profiles, corrected-age milestones, growth curves, suitability-gated
                recordings, screening flags, and clinician reviews.
              </p>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              {(role === "parent" || role === "admin") && (
                <Link to="/infant" className="mw-btn-primary">
                  Open Parent Dashboard <ArrowRight className="w-4 h-4" />
                </Link>
              )}
              {(role === "infant_clinician" || role === "admin") && (
                <Link to="/infant/clinician" className="mw-btn-dark">
                  <Stethoscope className="w-4 h-4" /> Open Clinician Portal
                </Link>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="mw-card p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-semibold flex items-center gap-2">
              <Bell className="w-4 h-4 text-[#EA580C]" /> Recent Notifications
            </h3>
            <Link to="/notifications" className="text-xs font-semibold text-[#EA580C]">
              View all
            </Link>
          </div>
          {notifications.length === 0 ? (
            <p className="text-sm text-[#6A6F78]">No notifications yet.</p>
          ) : (
            <div className="space-y-2.5">
              {notifications.map((n) => (
                <div key={n.id} className="rounded-lg border border-[#ECEAE4] p-3 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">{n.title}</span>
                    <Badge tone={n.is_read ? "neutral" : "coral"}>{n.module}</Badge>
                  </div>
                  <p className="text-xs text-[#5C616B] mt-1">{n.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="mw-card p-6 flex flex-col justify-between">
          <div>
            <h3 className="font-semibold flex items-center gap-2">
              <Bot className="w-4 h-4 text-[#EA580C]" /> MOVEWISE AI Assistant
            </h3>
            <p className="mt-2 text-sm text-[#5C616B]">
              Ask context-aware questions about your movement measurements, correction cues,
              screening flags, or clinician follow-up questions.
            </p>
          </div>
          <div className="mt-4 flex gap-2">
            <button onClick={() => setAssistantOpen(true)} className="mw-btn-dark">
              Open Assistant Drawer
            </button>
            <Link to="/assistant" className="mw-btn-secondary">
              Full Assistant Page
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
