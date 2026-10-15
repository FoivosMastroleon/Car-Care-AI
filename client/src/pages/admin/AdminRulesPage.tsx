import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { CalendarClock, Fuel, Gauge, ListChecks, Pencil, Plus, Trash2 } from "lucide-react";
import { createSystemRule, getSystemRules } from "@/api/admin";
import { deleteMaintenanceRule, updateMaintenanceRule } from "@/api/maintenanceRules";
import { systemRuleSchema, type SystemRuleFields } from "@/schemas/maintenanceRule";
import { FUEL_TYPES } from "@/schemas/vehicle";
import type { MaintenanceRule } from "@/types";
import EmptyState from "@/components/EmptyState";
import Modal from "@/components/Modal";
import Spinner from "@/components/Spinner";

const AdminRulesPage = () => {
  const [rules, setRules] = useState<MaintenanceRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [fuelFilter, setFuelFilter] = useState("all");
  const [editingRule, setEditingRule] = useState<MaintenanceRule | "new" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [listError, setListError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SystemRuleFields>({
    resolver: zodResolver(systemRuleSchema),
  });

  const load = async () => {
    setLoading(true);
    try {
      setRules(await getSystemRules());
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to load rules");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openAddModal = () => {
    setError(null);
    reset({ ruleName: "", category: "", description: "", intervalKm: "", intervalMonths: "", fuelTypes: [] });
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
      fuelTypes: rule.fuelTypes ?? [],
    });
    setEditingRule(rule);
  };

  const onSubmit = async (data: SystemRuleFields) => {
    setError(null);
    const payload = {
      ruleName: data.ruleName,
      category: data.category,
      description: data.description || null,
      intervalKm: data.intervalKm ? Number(data.intervalKm) : null,
      intervalMonths: data.intervalMonths ? Number(data.intervalMonths) : null,
      fuelTypes: data.fuelTypes.length > 0 ? data.fuelTypes : null,
    };
    try {
      if (editingRule && editingRule !== "new") {
        await updateMaintenanceRule(editingRule.id, payload);
      } else {
        await createSystemRule(payload);
      }
      setEditingRule(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save rule");
    }
  };

  const handleDelete = async (rule: MaintenanceRule) => {
    const message =
      `Delete the system rule "${rule.ruleName}"?\n\n` +
      "It disappears from every matching vehicle, its reminders are removed and linked services are unlinked.";
    if (!window.confirm(message)) return;
    setListError(null);
    try {
      await deleteMaintenanceRule(rule.id);
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to delete rule");
    }
  };

  const visible = rules.filter((rule) =>
    fuelFilter === "all"
      ? true
      : fuelFilter === "any"
        ? rule.fuelTypes == null
        : rule.fuelTypes == null || rule.fuelTypes.includes(fuelFilter)
  );

  return (
    <div>
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="page-title">System rules</h1>
          <p className="page-subtitle">Default maintenance schedule applied to every vehicle with a matching fuel type.</p>
        </div>
        <div className="flex gap-2">
          <select value={fuelFilter} onChange={(e) => setFuelFilter(e.target.value)} className="input w-40 capitalize">
            <option value="all">All rules</option>
            <option value="any">Every fuel type</option>
            {FUEL_TYPES.map((fuel) => (
              <option key={fuel} value={fuel}>
                Applies to {fuel}
              </option>
            ))}
          </select>
          <button onClick={openAddModal} className="btn btn-primary">
            <Plus size={16} /> Add rule
          </button>
        </div>
      </div>

      {listError && <p className="alert-error mb-4">{listError}</p>}

      {loading ? (
        <Spinner />
      ) : visible.length === 0 ? (
        <EmptyState
          icon={ListChecks}
          title="No system rules"
          text="Add the standard services (oil change, brakes, tyres...) so every vehicle gets them automatically."
        />
      ) : (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wide text-muted">
                <th className="px-5 py-3 font-medium">Rule</th>
                <th className="px-5 py-3 font-medium">Applies to</th>
                <th className="px-5 py-3 font-medium">Interval</th>
                <th className="px-5 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {visible.map((rule) => (
                <tr key={rule.id} className="transition-colors hover:bg-surface-2">
                  <td className="px-5 py-3">
                    <p className="font-medium text-fg">{rule.ruleName}</p>
                    <p className="text-xs capitalize text-muted">
                      {rule.category}
                      {rule.description && ` · ${rule.description}`}
                    </p>
                  </td>
                  <td className="px-5 py-3">
                    <span className="chip bg-surface-3 capitalize text-fg-soft">
                      <Fuel size={12} /> {rule.fuelTypes?.join(", ") ?? "Every fuel type"}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      {rule.intervalKm != null && (
                        <span className="chip bg-brand-500/10 text-brand-300 ring-1 ring-inset ring-brand-500/20">
                          <Gauge size={12} /> {rule.intervalKm.toLocaleString()} km
                        </span>
                      )}
                      {rule.intervalMonths != null && (
                        <span className="chip bg-cyan-500/10 text-cyan-300 ring-1 ring-inset ring-cyan-500/20">
                          <CalendarClock size={12} /> {rule.intervalMonths} mo
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-5 py-3">
                    <div className="flex justify-end gap-1">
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
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editingRule && (
        <Modal
          title={editingRule === "new" ? "Add system rule" : "Edit system rule"}
          onClose={() => setEditingRule(null)}
        >
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <div>
              <label className="label">Name</label>
              <input {...register("ruleName")} placeholder="e.g. Oil change" className="input" />
              {errors.ruleName && <p className="field-error">{errors.ruleName.message}</p>}
            </div>

            <div>
              <label className="label">Category</label>
              <input {...register("category")} placeholder="engine" className="input" />
              {errors.category && <p className="field-error">{errors.category.message}</p>}
            </div>

            <div>
              <label className="label">Applies to</label>
              <div className="flex flex-wrap gap-2">
                {FUEL_TYPES.map((fuel) => (
                  <label
                    key={fuel}
                    className="flex cursor-pointer items-center gap-2 rounded-lg bg-surface-2 px-3 py-1.5 text-sm capitalize text-fg-soft hover:bg-surface-3"
                  >
                    <input type="checkbox" value={fuel} {...register("fuelTypes")} className="accent-sky-500" />
                    {fuel}
                  </label>
                ))}
              </div>
              <p className="mt-1 text-xs text-faint">Leave all unticked for every fuel type. An oil change, for example, skips electric.</p>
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
              {errors.intervalKm && <p className="field-error">{errors.intervalKm.message}</p>}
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

export default AdminRulesPage;
