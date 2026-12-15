import React, { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  Baby,
  BarChart3,
  Bell,
  Bot,
  ClipboardCheck,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  Shield,
  Stethoscope,
  UserCircle,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useModule } from "../context/ModuleContext";
import { AssistantPanel } from "../chatbot/AssistantWidget";

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { assistantOpen, setAssistantOpen, activeModule } = useModule();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (!user) return;
    api
      .get<Array<{ id: number }>>("/notifications?unread_only=true")
      .then((items) => setUnreadCount(items.length))
      .catch(() => {});
  }, [user]);

  const role = user?.role;
  const isSportsUser = role === "sports_user" || role === "admin";
  const isPhysio = role === "sports_physio" || role === "admin";
  const isParent = role === "parent" || role === "admin";
  const isInfantClinician = role === "infant_clinician" || role === "admin";
  const isAdmin = role === "admin";

  const navItems: Array<{ to: string; label: string; icon: React.ReactNode; show: boolean }> = [
    { to: "/dashboard", label: "Overview", icon: <LayoutDashboard className="w-4 h-4" />, show: true },
    { to: "/sports", label: "Sports Movement", icon: <Activity className="w-4 h-4" />, show: isSportsUser },
    { to: "/sports/history", label: "Movement History", icon: <History className="w-4 h-4" />, show: isSportsUser },
    { to: "/sports/analytics", label: "Progress Analytics", icon: <BarChart3 className="w-4 h-4" />, show: isSportsUser },
    { to: "/sports/physio", label: "Physio Review", icon: <ClipboardCheck className="w-4 h-4" />, show: isPhysio },
    { to: "/infant", label: "Infant Development", icon: <Baby className="w-4 h-4" />, show: isParent },
    { to: "/infant/clinician", label: "Clinician Review", icon: <Stethoscope className="w-4 h-4" />, show: isInfantClinician },
    { to: "/assistant", label: "AI Assistant", icon: <Bot className="w-4 h-4" />, show: true },
    {
      to: "/notifications",
      label: unreadCount > 0 ? `Notifications (${unreadCount})` : "Notifications",
      icon: <Bell className="w-4 h-4" />,
      show: true,
    },
    { to: "/profile", label: "Profile", icon: <UserCircle className="w-4 h-4" />, show: true },
    { to: "/privacy", label: "Privacy & Settings", icon: <Shield className="w-4 h-4" />, show: true },
    { to: "/account", label: "Account Settings", icon: <Settings className="w-4 h-4" />, show: true },
    { to: "/admin/audit", label: "Admin Audit", icon: <Shield className="w-4 h-4" />, show: isAdmin },
  ];

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-[#181A1F] text-white w-64">
      <div className="px-5 py-5 border-b border-[#2C3039] flex items-center justify-between">
        <Link to="/dashboard" className="flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-lg bg-[#EA580C] flex items-center justify-center font-bold text-white">
            M
          </div>
          <div>
            <div className="font-bold tracking-tight text-sm">MOVEWISE</div>
            <div className="text-[10px] text-gray-400 uppercase tracking-wider">
              {user?.role_display}
            </div>
          </div>
        </Link>
        <button onClick={() => setMobileOpen(false)} className="lg:hidden text-gray-400">
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {navItems
          .filter((item) => item.show)
          .map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/sports" || item.to === "/infant"}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? "bg-[#EA580C] text-white"
                    : "text-gray-300 hover:bg-[#242830] hover:text-white"
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
      </nav>

      <div className="p-3 border-t border-[#2C3039]">
        <div className="px-3 py-2 mb-2 rounded-lg bg-[#242830] text-xs">
          <div className="font-medium text-white truncate">{user?.full_name}</div>
          <div className="text-gray-400 truncate">{user?.email}</div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-gray-300 hover:bg-[#242830] hover:text-white transition"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F7F6F3]">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block shrink-0">{sidebarContent}</aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10">{sidebarContent}</div>
        </div>
      )}

      {/* Main area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-[#E5E2DC] px-4 lg:px-8 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-[#E5E2DC] text-[#181A1F]"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="text-xs font-medium text-[#5C616B]">
              Active Context:{" "}
              <span className="font-semibold text-[#181A1F] uppercase">{activeModule}</span>
            </div>
            {user?.is_demo && (
              <span className="hidden sm:inline-flex rounded-full bg-[#FFF5F0] border border-[#FED7AA] px-2.5 py-0.5 text-[11px] font-medium text-[#C2410C]">
                Synthetic Demo Account
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <Link to="/notifications" className="mw-btn-secondary py-1.5 px-3 relative">
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="ml-1 rounded-full bg-[#EA580C] text-white px-1.5 py-0.2 text-[10px] font-bold">
                  {unreadCount}
                </span>
              )}
            </Link>
            <button
              onClick={() => setAssistantOpen(!assistantOpen)}
              className="mw-btn-dark py-1.5 px-3"
            >
              <Bot className="w-4 h-4 text-[#F97316]" />
              <span className="hidden sm:inline">AI Assistant</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>

      <AssistantPanel />
    </div>
  );
};
