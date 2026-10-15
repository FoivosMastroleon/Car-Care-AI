import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertTriangle, ArrowRight, Car, CheckCircle2, CircleHelp, Clock, Plus, Sparkles, X } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useAuth } from "@/context/AuthProvider";
import { getMyVehicles } from "@/api/vehicles";
import { getMaintenanceStatus } from "@/api/maintenanceStatus";
import type { MaintenanceStatus, Vehicle } from "@/types";
import Card from "@/components/Card";
import StatusBadge from "@/components/StatusBadge";
import Spinner from "@/components/Spinner";
import { RULE_KIND_LABELS, ruleKind } from "@/lib/rules";
import { displayName } from "@/lib/user";

type AttentionItem = { vehicle: Vehicle; status: MaintenanceStatus };
// Jobs with no history are grouped per car, so a new car with many of them doesn't bury what's overdue.
type UnknownGroup = { vehicle: Vehicle; statuses: MaintenanceStatus[] };
type AttentionFilter = "overdue" | "due_soon" | "no_history" | null;

const FILTER_LABELS: Record<Exclude<AttentionFilter, null>, string> = {
  overdue: "Overdue",
  due_soon: "Due soon",
  no_history: "Unknown",
};

const EMPTY_MESSAGES: Record<Exclude<AttentionFilter, null>, string> = {
  overdue: "Nothing is overdue.",
  due_soon: "Nothing is due soon.",
  no_history: "We know when every job was last done.",
};

const greeting = () => {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
};

type StatCardProps = {
  icon: LucideIcon;
  label: string;
  value: number | string;
  tone: string;
  hint: string;
  onClick: () => void;
  active?: boolean;
};

const StatCard = ({ icon: Icon, label, value, tone, hint, onClick, active = false }: StatCardProps) => (
  <button
    onClick={onClick}
    className={`card card-interactive group flex items-center gap-4 text-left ${
      active ? "border-brand-400/60 bg-surface-2 ring-1 ring-brand-400/30" : ""
    }`}
  >
    <span className={`flex h-11 w-11 items-center justify-center rounded-xl ring-1 ring-inset ${tone}`}>
      <Icon size={20} />
    </span>
    <div className="flex-1">
      <p className="text-2xl font-semibold text-fg">{value}</p>
      <p className="text-xs uppercase tracking-wide text-muted">{label}</p>
    </div>
    <span className="flex items-center gap-1 text-xs text-faint opacity-0 transition-opacity group-hover:opacity-100">
      {hint} <ArrowRight size={14} />
    </span>
  </button>
);

const HomePage = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [attention, setAttention] = useState<AttentionItem[]>([]);
  const [unknown, setUnknown] = useState<UnknownGroup[]>([]);
  const [filter, setFilter] = useState<AttentionFilter>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const vehicleData = await getMyVehicles();
        setVehicles(vehicleData);
        const statuses = await Promise.all(vehicleData.map((vehicle) => getMaintenanceStatus(vehicle.id)));
        const items = vehicleData.flatMap((vehicle, i) =>
          statuses[i]
            .filter((status) => status.status === "overdue" || status.status === "due_soon")
            .map((status) => ({ vehicle, status }))
        );
        items.sort((a, b) => (a.status.status === b.status.status ? 0 : a.status.status === "overdue" ? -1 : 1));
        setAttention(items);
        setUnknown(
          vehicleData
            .map((vehicle, i) => ({ vehicle, statuses: statuses[i].filter((status) => status.status === "no_history") }))
            .filter((group) => group.statuses.length > 0)
        );
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const overdue = attention.filter((item) => item.status.status === "overdue").length;
  const dueSoon = attention.length - overdue;
  const unknownCount = unknown.reduce((sum, group) => sum + group.statuses.length, 0);
  const visibleItems = filter === "no_history" ? [] : filter ? attention.filter((item) => item.status.status === filter) : attention;
  const visibleUnknown = filter === null || filter === "no_history" ? unknown : [];
  const nothingToShow = visibleItems.length === 0 && visibleUnknown.length === 0;

  const toggleFilter = (value: Exclude<AttentionFilter, null>) =>
    setFilter((current) => (current === value ? null : value));

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="page-title">
            {greeting()}, {user && displayName(user)}
          </h1>
          <p className="page-subtitle">Here's how your garage is doing today.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/vehicles" className="btn btn-secondary">
            <Plus size={16} /> Add vehicle
          </Link>
          <Link to="/assistant" className="btn btn-primary">
            <Sparkles size={16} /> Ask AI
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          icon={Car}
          label="Vehicles"
          value={loading ? "–" : vehicles.length}
          tone="bg-brand-500/10 text-brand-400 ring-brand-500/20"
          hint="View all"
          onClick={() => navigate("/vehicles")}
        />
        <StatCard
          icon={AlertTriangle}
          label="Overdue"
          value={loading ? "–" : overdue}
          tone="bg-rose-500/10 text-rose-400 ring-rose-500/20"
          hint={filter === "overdue" ? "Show all" : "Show"}
          onClick={() => toggleFilter("overdue")}
          active={filter === "overdue"}
        />
        <StatCard
          icon={Clock}
          label="Due soon"
          value={loading ? "–" : dueSoon}
          tone="bg-amber-500/10 text-amber-400 ring-amber-500/20"
          hint={filter === "due_soon" ? "Show all" : "Show"}
          onClick={() => toggleFilter("due_soon")}
          active={filter === "due_soon"}
        />
        <StatCard
          icon={CircleHelp}
          label="Unknown"
          value={loading ? "–" : unknownCount}
          tone="bg-slate-500/10 text-slate-300 ring-slate-500/20"
          hint={filter === "no_history" ? "Show all" : "Show"}
          onClick={() => toggleFilter("no_history")}
          active={filter === "no_history"}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        <section className="lg:col-span-3">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-muted">
              Needs attention
              {filter && <span className="text-fg-soft"> · {FILTER_LABELS[filter]}</span>}
            </h2>
            {filter && (
              <button onClick={() => setFilter(null)} className="btn btn-ghost btn-sm">
                <X size={14} /> Show all
              </button>
            )}
          </div>
          {loading ? (
            <Spinner />
          ) : nothingToShow ? (
            <Card className="flex items-center gap-3">
              <CheckCircle2 className="text-emerald-400" size={20} />
              <p className="text-sm text-fg-soft">
                {vehicles.length === 0
                  ? "Add a vehicle to start tracking its maintenance."
                  : filter
                    ? EMPTY_MESSAGES[filter]
                    : "All caught up. Nothing is due right now."}
              </p>
            </Card>
          ) : (
            <div className="space-y-2">
              {visibleItems.map(({ vehicle, status }) => (
                <Link
                  key={`${vehicle.id}-${status.ruleId}`}
                  to={`/vehicles/${vehicle.id}`}
                  className="card card-interactive flex items-center justify-between gap-3 py-3.5"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-fg">
                      {status.ruleName}
                      {status.scope === "custom" || status.isCustomized ? (
                        <span className="ml-2 text-xs font-normal text-faint">{RULE_KIND_LABELS[ruleKind(status)]}</span>
                      ) : null}
                    </p>
                    <p className="truncate text-xs text-muted">
                      {vehicle.make} {vehicle.model} · {vehicle.licensePlate}
                    </p>
                  </div>
                  <StatusBadge status={status.status} />
                </Link>
              ))}
              {visibleUnknown.map(({ vehicle, statuses }) => (
                <Link
                  key={`${vehicle.id}-unknown`}
                  to={`/vehicles/${vehicle.id}`}
                  className="card card-interactive flex items-center justify-between gap-3 py-3.5"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-fg">
                      {statuses.length} {statuses.length === 1 ? "job" : "jobs"} with unknown history
                    </p>
                    <p className="truncate text-xs text-muted">
                      {vehicle.make} {vehicle.model} ·{" "}
                      {statuses.slice(0, 2).map((status) => status.ruleName).join(", ")}
                      {statuses.length > 2 && `, +${statuses.length - 2} more`}
                    </p>
                    <p className="mt-0.5 text-xs text-faint">Check when they were last done and log them.</p>
                  </div>
                  <StatusBadge status="no_history" />
                </Link>
              ))}
            </div>
          )}
        </section>

        <section className="lg:col-span-2">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted">Your garage</h2>
          {loading ? (
            <Spinner />
          ) : vehicles.length === 0 ? (
            <Card>
              <p className="text-sm text-muted">No vehicles yet.</p>
            </Card>
          ) : (
            <div className="space-y-2">
              {vehicles.map((vehicle) => (
                <Link
                  key={vehicle.id}
                  to={`/vehicles/${vehicle.id}`}
                  className="card card-interactive flex items-center gap-3 py-3"
                >
                  {vehicle.photo ? (
                    <img src={vehicle.photo} alt="" className="h-10 w-10 rounded-lg object-cover" />
                  ) : (
                    <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-surface-3 text-muted">
                      <Car size={18} />
                    </span>
                  )}
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-fg">
                      {vehicle.make} {vehicle.model}
                    </p>
                    <p className="text-xs text-muted">{vehicle.mileage.toLocaleString()} km</p>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
};

export default HomePage;
