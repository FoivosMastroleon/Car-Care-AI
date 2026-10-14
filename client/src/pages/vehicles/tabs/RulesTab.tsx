import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { CalendarClock, Gauge, ListChecks, Lock, Pencil, Plus, Trash2 } from "lucide-react";
import {
  getMaintenanceRules,
  createMaintenanceRule,
  updateMaintenanceRule,
  deleteMaintenanceRule,
} from "@/api/maintenanceRules";
import {
  createMaintenanceRuleSchema,
  type CreateMaintenanceRuleFields,
} from "@/schemas/maintenanceRule";
import { useAuth } from "@/context/AuthProvider";
import type { MaintenanceRule } from "@/types";
import Card from "@/components/Card";
import EmptyState from "@/components/EmptyState";
import Modal from "@/components/Modal";
import SectionHeader from "@/components/SectionHeader";
import Spinner from "@/components/Spinner";

const RulesTab = ({ vehicleId }: { vehicleId: string }) => {
  const { user } = useAuth();
  const [rules, setRules] = useState<MaintenanceRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingRule, setEditingRule] = useState<MaintenanceRule | "new" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [listError, setListError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateMaintenanceRuleFields>({
    resolver: zodResolver(createMaintenanceRuleSchema),
  });

  const load = async () => {
    setLoading(true);
    try {
      setRules(await getMaintenanceRules(vehicleId));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [vehicleId]);

  const canEdit = (rule: MaintenanceRule) => rule.scope === "custom" || user?.role === "admin";

  const openAddModal = () => {
    setError(null);
    reset({ ruleName: "", category: "", description: "", intervalKm: "", intervalMonths: "" });
    setEditingRule("new");
  };

  const openEditModal = (rule: MaintenanceRule) => {
    setError(null);
    reset({
      ruleName: rule.ruleName,
      category: rule.category ?? "",
      description: rule.description ?? "",
      intervalKm: rule.intervalKm != null ? String(rule.intervalKm) : "",
      intervalMonths: rule.intervalMonths != null ? String(rule.intervalMonths) : "",
    });
    setEditingRule(rule);
  };

  const onSubmit = async (data: CreateMaintenanceRuleFields) => {
    setError(null);
    const payload = {
      ruleName: data.ruleName,
      category: data.category,
      description: data.description || null,
      intervalKm: data.intervalKm ? Number(data.intervalKm) : null,
      intervalMonths: data.intervalMonths ? Number(data.intervalMonths) : null,
    };
    try {
      if (editingRule && editingRule !== "new") {
        await updateMaintenanceRule(editingRule.id, payload);
      } else {
        await createMaintenanceRule(vehicleId, payload);
      }
      setEditingRule(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save rule");
    }
  };

  const handleDelete = async (rule: MaintenanceRule) => {
    if (!window.confirm(`Delete the rule "${rule.ruleName}"?`)) return;
    setListError(null);
    try {
      await deleteMaintenanceRule(rule.id);
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to delete rule");
    }
  };

  return (
    <div>
      <SectionHeader
        title="Maintenance rules"
        subtitle="System rules apply to every car with this fuel type. Add your own for anything else."
        action={
          <button onClick={openAddModal} className="btn btn-primary">
            <Plus size={16} /> Add rule
          </button>
        }
      />

      {listError && <p className="alert-error mb-4">{listError}</p>}

      {loading ? (
        <Spinner />
      ) : rules.length === 0 ? (
        <EmptyState icon={ListChecks} title="No rules yet" text="Rules tell the app how often each service is due." />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rules.map((rule) => (
            <Card key={rule.id} className="flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h3 className="font-medium text-fg">{rule.ruleName}</h3>
                  {rule.category && <p className="text-xs capitalize text-muted">{rule.category}</p>}
                </div>
                {canEdit(rule) ? (
                  <div className="flex shrink-0 gap-1">
                    <button onClick={() => openEditModal(rule)} className="icon-btn" aria-label="Edit rule">
                      <Pencil size={15} />
                    </button>
                    <button
                      onClick={() => handleDelete(rule)}
                      className="icon-btn hover:text-rose-400"
                      aria-label="Delete rule"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                ) : (
                  <span className="chip bg-surface-3 text-muted" title="System rules are managed by the admin">
                    <Lock size={11} /> System
                  </span>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                {rule.intervalKm != null && (
                  <span className="chip bg-brand-500/10 text-brand-300 ring-1 ring-inset ring-brand-500/20">
                    <Gauge size={12} /> {rule.intervalKm.toLocaleString()} km
                  </span>
                )}
                {rule.intervalMonths != null && (
                  <span className="chip bg-cyan-500/10 text-cyan-300 ring-1 ring-inset ring-cyan-500/20">
                    <CalendarClock size={12} /> {rule.intervalMonths} months
                  </span>
                )}
                {rule.scope === "custom" && <span className="chip bg-surface-3 text-fg-soft">Custom</span>}
              </div>

              {rule.description && <p className="text-sm text-fg-soft">{rule.description}</p>}
            </Card>
          ))}
        </div>
      )}

      {editingRule && (
        <Modal
          title={editingRule === "new" ? "Add maintenance rule" : "Edit maintenance rule"}
          onClose={() => setEditingRule(null)}
        >
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <div>
              <label className="label">Name</label>
              <input {...register("ruleName")} placeholder="e.g. Timing belt replacement" className="input" />
              {errors.ruleName && <p className="field-error">{errors.ruleName.message}</p>}
            </div>

            <div>
              <label className="label">Category</label>
              <input {...register("category")} placeholder="e.g. engine, brakes, tyres" className="input" />
              {errors.category && <p className="field-error">{errors.category.message}</p>}
            </div>

            <div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Every (km)</label>
                  <input type="number" {...register("intervalKm")} placeholder="15000" className="input" />
                </div>
                <div>
                  <label className="label">Every (months)</label>
                  <input type="number" {...register("intervalMonths")} placeholder="12" className="input" />
                </div>
              </div>
              {errors.intervalKm ? (
                <p className="field-error">{errors.intervalKm.message}</p>
              ) : (
                <p className="mt-1 text-xs text-faint">Fill in one or both. Whichever comes first wins.</p>
              )}
            </div>

            <div>
              <label className="label">Description (optional)</label>
              <textarea {...register("description")} rows={2} className="input resize-none" />
            </div>

            <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
              {isSubmitting ? "Saving..." : editingRule === "new" ? "Add rule" : "Save changes"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default RulesTab;
