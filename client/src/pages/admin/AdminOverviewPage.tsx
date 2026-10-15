import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Car, CarFront, ListChecks, MessageSquare, Receipt, Sparkles, Users, Wrench } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { getAdminStats, getUsers } from "@/api/admin";
import type { AdminStats, User, UserRole } from "@/types";
import Card from "@/components/Card";
import Spinner from "@/components/Spinner";
import { displayName, initial } from "@/lib/user";

const ROLE_COLORS: Record<UserRole, string> = {
  owner: "bg-brand-400",
  mechanic: "bg-amber-400",
  admin: "bg-fuchsia-400",
};

type StatProps = {
  icon: LucideIcon;
  label: string;
  value: string | number;
  detail?: string;
  tone: string;
  to?: string;
};

const Stat = ({ icon: Icon, label, value, detail, tone, to }: StatProps) => {
  const body = (
    <>
      <div className="flex items-center justify-between">
        <span className={`flex h-10 w-10 items-center justify-center rounded-xl ring-1 ring-inset ${tone}`}>
          <Icon size={18} />
        </span>
        {to && <ArrowRight size={16} className="text-faint opacity-0 transition-opacity group-hover:opacity-100" />}
      </div>
      <p className="mt-4 text-2xl font-semibold text-fg">{value}</p>
      <p className="text-xs uppercase tracking-wide text-muted">{label}</p>
      {detail && <p className="mt-1 text-xs text-faint">{detail}</p>}
    </>
  );

  return to ? (
    <Link to={to} className="card card-interactive group">
      {body}
    </Link>
  ) : (
    <div className="card">{body}</div>
  );
};

const AdminOverviewPage = () => {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [recentUsers, setRecentUsers] = useState<User[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getAdminStats(), getUsers({ pageSize: 5 })])
      .then(([statsData, users]) => {
        setStats(statsData);
        setRecentUsers(users.items);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load stats"));
  }, []);

  if (error) return <p className="alert-error">{error}</p>;
  if (!stats) return <Spinner />;

  const roles = Object.entries(stats.usersByRole) as [UserRole, number][];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">Admin overview</h1>
        <p className="page-subtitle">How the whole platform is doing.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          icon={Users}
          label="Users"
          value={stats.totalUsers}
          detail={`+${stats.newUsersLast30Days} in the last 30 days`}
          tone="bg-brand-500/10 text-brand-400 ring-brand-500/20"
          to="/admin/users"
        />
        <Stat
          icon={Car}
          label="Vehicles"
          value={stats.totalVehicles}
          tone="bg-cyan-500/10 text-cyan-400 ring-cyan-500/20"
          to="/admin/vehicles"
        />
        <Stat
          icon={Wrench}
          label="Services logged"
          value={stats.totalMaintenanceRecords}
          tone="bg-emerald-500/10 text-emerald-400 ring-emerald-500/20"
        />
        <Stat
          icon={Receipt}
          label="Expenses tracked"
          value={Number(stats.totalExpenseAmount).toLocaleString(undefined, { minimumFractionDigits: 2 })}
          detail={`${stats.totalExpenses} entries`}
          tone="bg-amber-500/10 text-amber-400 ring-amber-500/20"
        />
        <Stat
          icon={ListChecks}
          label="Maintenance rules"
          value={stats.systemRules + stats.customRules}
          detail={`${stats.systemRules} system · ${stats.customRules} custom`}
          tone="bg-violet-500/10 text-violet-400 ring-violet-500/20"
          to="/admin/rules"
        />
        <Stat
          icon={Sparkles}
          label="AI questions today"
          value={stats.aiMessagesToday}
          tone="bg-fuchsia-500/10 text-fuchsia-400 ring-fuchsia-500/20"
        />
        <Stat
          icon={MessageSquare}
          label="AI conversations"
          value={stats.totalConversations}
          tone="bg-sky-500/10 text-sky-400 ring-sky-500/20"
        />
        <Stat
          icon={CarFront}
          label="Avg. vehicles per user"
          value={stats.totalUsers ? (stats.totalVehicles / stats.totalUsers).toFixed(1) : "0"}
          tone="bg-slate-500/10 text-slate-300 ring-slate-500/20"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted">Users by role</h2>
          <div className="mt-4 flex h-2.5 overflow-hidden rounded-full bg-surface-3">
            {roles.map(([role, count]) =>
              count > 0 ? (
                <div
                  key={role}
                  className={ROLE_COLORS[role]}
                  style={{ width: `${(count / Math.max(stats.totalUsers, 1)) * 100}%` }}
                />
              ) : null
            )}
          </div>
          <div className="mt-4 space-y-2">
            {roles.map(([role, count]) => (
              <div key={role} className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 capitalize text-fg-soft">
                  <span className={`h-2 w-2 rounded-full ${ROLE_COLORS[role]}`} />
                  {role}
                </span>
                <span className="font-medium text-fg">{count}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-muted">Newest users</h2>
            <Link to="/admin/users" className="link text-xs">
              View all
            </Link>
          </div>
          <div className="mt-3 divide-y divide-line">
            {recentUsers.map((user) => (
              <div key={user.id} className="flex items-center gap-3 py-2.5">
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-surface-3 text-xs font-semibold text-fg-soft">
                  {initial(user)}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-fg">{displayName(user)}</p>
                  {user.username && <p className="truncate text-xs text-muted">{user.email}</p>}
                </div>
                <span className="text-xs text-faint">{new Date(user.createdAt).toLocaleDateString()}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};

export default AdminOverviewPage;
