type Status = "ok" | "due_soon" | "overdue" | "no_history";

const STYLES: Record<Status, string> = {
  ok: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  due_soon: "bg-amber-500/10 text-amber-300 ring-amber-500/25",
  overdue: "bg-rose-500/10 text-rose-300 ring-rose-500/25",
  no_history: "bg-slate-500/10 text-slate-300 ring-slate-500/25",
};

const DOTS: Record<Status, string> = {
  ok: "bg-emerald-400",
  due_soon: "bg-amber-400",
  overdue: "bg-rose-400 animate-pulse",
  no_history: "bg-slate-400",
};

const LABELS: Record<Status, string> = {
  ok: "OK",
  due_soon: "Due soon",
  overdue: "Overdue",
  no_history: "No history",
};

const StatusBadge = ({ status }: { status: Status }) => (
  <span className={`chip ring-1 ring-inset ${STYLES[status]}`}>
    <span className={`h-1.5 w-1.5 rounded-full ${DOTS[status]}`} />
    {LABELS[status]}
  </span>
);

export default StatusBadge;
