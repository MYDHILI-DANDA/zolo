import React, { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const AdminAuditPage: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.get<any[]>("/privacy/audit-logs"), api.get<any[]>("/users/admin/list")])
      .then(([l, u]) => {
        setLogs(l);
        setUsers(u);
      })
      .catch((e) => setError(e?.message || "Failed to load admin logs"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Shield className="w-6 h-6 text-[#EA580C]" /> Administrator Console & Audit Logs
        </h1>
        <p className="text-sm text-[#5C616B]">Controlled user directory and security audit trail.</p>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="mw-card p-5 overflow-x-auto">
        <h2 className="font-semibold mb-3">Registered Accounts ({users.length})</h2>
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-[#6A6F78] border-b border-[#E5E2DC]">
            <tr>
              <th className="py-2 pr-4">Name</th>
              <th className="py-2 pr-4">Email</th>
              <th className="py-2 pr-4">Role</th>
              <th className="py-2">Demo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#ECEAE4]">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="py-2 pr-4 font-medium">{u.full_name}</td>
                <td className="py-2 pr-4">{u.email}</td>
                <td className="py-2 pr-4"><Badge>{u.role_display}</Badge></td>
                <td className="py-2">{u.is_demo ? "Synthetic" : "Standard"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mw-card p-5 overflow-x-auto">
        <h2 className="font-semibold mb-3">Recent Security Audit Events ({logs.length})</h2>
        <table className="w-full text-xs text-left">
          <thead className="uppercase text-[#6A6F78] border-b border-[#E5E2DC]">
            <tr>
              <th className="py-2 pr-4">Time</th>
              <th className="py-2 pr-4">Actor</th>
              <th className="py-2 pr-4">Action</th>
              <th className="py-2 pr-4">Module</th>
              <th className="py-2">Resource</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#ECEAE4]">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="py-2 pr-4 whitespace-nowrap">{new Date(l.created_at).toLocaleString()}</td>
                <td className="py-2 pr-4">{l.actor_email || "anonymous"}</td>
                <td className="py-2 pr-4 font-semibold">{l.action}</td>
                <td className="py-2 pr-4"><Badge>{l.module}</Badge></td>
                <td className="py-2">{l.resource_type} #{l.resource_id}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
