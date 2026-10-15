import { useEffect, useState } from "react";
import { AlertTriangle, BellOff, CheckCircle2, Clock } from "lucide-react";
import { getReminders, dismissReminder } from "@/api/reminders";
import { getMaintenanceRules } from "@/api/maintenanceRules";
import type { Reminder, VehicleMaintenanceRule } from "@/types";
import { ruleKind } from "@/lib/rules";
import RuleKindChip from "@/components/RuleKindChip";
import EmptyState from "@/components/EmptyState";
import SectionHeader from "@/components/SectionHeader";
import Spinner from "@/components/Spinner";
import StatusBadge from "@/components/StatusBadge";

const RemindersTab = ({ vehicleId }: { vehicleId: string }) => {
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [rules, setRules] = useState<VehicleMaintenanceRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [includeDismissed, setIncludeDismissed] = useState(false);

  const load = async (showDismissed: boolean) => {
    setLoading(true);
    try {
      const [reminderData, ruleData] = await Promise.all([
        getReminders(vehicleId, showDismissed),
        getMaintenanceRules(vehicleId),
      ]);
      setReminders(reminderData);
      setRules(ruleData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(includeDismissed);
  }, [vehicleId, includeDismissed]);

  const findRule = (ruleId: string) => rules.find((r) => r.id === ruleId);

  const handleDismiss = async (id: string) => {
    await dismissReminder(vehicleId, id);
    await load(includeDismissed);
  };

  return (
    <div>
      <SectionHeader
        title="Reminders"
        subtitle="Created automatically when a service is coming up or overdue."
        action={
          <label className="flex cursor-pointer select-none items-center gap-2 text-sm text-muted">
            <input
              type="checkbox"
              checked={includeDismissed}
              onChange={(e) => setIncludeDismissed(e.target.checked)}
              className="h-4 w-4 accent-sky-500"
            />
            Show dismissed
          </label>
        }
      />

      {loading ? (
        <Spinner />
      ) : reminders.length === 0 ? (
        <EmptyState icon={CheckCircle2} title="Nothing needs your attention" text="You'll see a reminder here when a service is due soon." />
      ) : (
        <div className="space-y-3">
          {reminders.map((reminder) => {
            const overdue = reminder.status === "overdue";
            const Icon = reminder.dismissed ? BellOff : overdue ? AlertTriangle : Clock;
            return (
              <div
                key={reminder.id}
                className={`card flex items-center gap-4 ${
                  reminder.dismissed ? "opacity-60" : overdue ? "border-rose-500/30" : "border-amber-500/30"
                }`}
              >
                <span
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                    reminder.dismissed
                      ? "bg-surface-3 text-muted"
                      : overdue
                        ? "bg-rose-500/10 text-rose-400"
                        : "bg-amber-500/10 text-amber-400"
                  }`}
                >
                  <Icon size={18} />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <p className="font-medium text-fg">{findRule(reminder.maintenanceRuleId)?.ruleName ?? "Unknown rule"}</p>
                    {findRule(reminder.maintenanceRuleId) && (
                      <RuleKindChip kind={ruleKind(findRule(reminder.maintenanceRuleId)!)} />
                    )}
                  </div>
                  <p className="text-xs text-muted">
                    {reminder.dismissed
                      ? `${reminder.dismissedByUser ? "Dismissed" : "Resolved"}${
                          reminder.dismissedAt ? ` on ${new Date(reminder.dismissedAt).toLocaleDateString()}` : ""
                        }`
                      : `Since ${new Date(reminder.createdAt).toLocaleDateString()}`}
                  </p>
                </div>
                <StatusBadge status={reminder.status} />
                {!reminder.dismissed && (
                  <button onClick={() => handleDismiss(reminder.id)} className="btn btn-secondary btn-sm">
                    Dismiss
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default RemindersTab;
