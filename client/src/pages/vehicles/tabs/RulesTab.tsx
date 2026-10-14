import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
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
import Modal from "@/components/Modal";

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
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-slate-900">Maintenance Rules</h2>
        <button
          onClick={openAddModal}
          className="px-4 py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 transition-colors"
        >
          + Add Rule
        </button>
      </div>

      {listError && <p className="text-red-600 text-sm mb-4">{listError}</p>}

      {loading ? (
        <p className="text-slate-500 text-sm">Loading...</p>
      ) : rules.length === 0 ? (
        <Card>
          <p className="text-slate-500 text-sm">No rules yet.</p>
        </Card>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {rules.map((rule) => (
            <Card key={rule.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-medium text-slate-900">{rule.ruleName}</h3>
                  <div className="flex items-center gap-2 mt-1">
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full ${
                        rule.scope === "system" ? "bg-slate-100 text-slate-600" : "bg-brand-50 text-brand-700"
                      }`}
                    >
                      {rule.scope === "system" ? "System" : "Custom"}
                    </span>
                    {rule.category && <span className="text-xs text-slate-400 capitalize">{rule.category}</span>}
                  </div>
                </div>
                {canEdit(rule) && (
                  <div className="flex gap-2 text-sm">
                    <button onClick={() => openEditModal(rule)} className="text-slate-400 hover:text-brand-600">
                      Edit
                    </button>
                    <button onClick={() => handleDelete(rule)} className="text-slate-400 hover:text-red-600">
                      Delete
                    </button>
                  </div>
                )}
              </div>
              <div className="text-sm text-slate-500 mt-2 space-y-0.5">
                {rule.intervalKm != null && <p>Every {rule.intervalKm.toLocaleString()} km</p>}
                {rule.intervalMonths != null && <p>Every {rule.intervalMonths} months</p>}
                {rule.description && <p className="text-slate-600">{rule.description}</p>}
              </div>
            </Card>
          ))}
        </div>
      )}

      {editingRule && (
        <Modal
          title={editingRule === "new" ? "Add Maintenance Rule" : "Edit Maintenance Rule"}
          onClose={() => setEditingRule(null)}
        >
          {error && <p className="text-red-600 text-sm mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <div>
              <label className="block text-sm text-slate-600 mb-1">Name</label>
              <input
                {...register("ruleName")}
                placeholder="e.g. Timing belt replacement"
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              />
              {errors.ruleName && <p className="text-red-600 text-xs mt-1">{errors.ruleName.message}</p>}
            </div>

            <div>
              <label className="block text-sm text-slate-600 mb-1">Category</label>
              <input
                {...register("category")}
                placeholder="e.g. engine, brakes, tyres"
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              />
              {errors.category && <p className="text-red-600 text-xs mt-1">{errors.category.message}</p>}
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-slate-600 mb-1">Interval (km)</label>
                <input
                  type="number"
                  {...register("intervalKm")}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                />
              </div>
              <div>
                <label className="block text-sm text-slate-600 mb-1">Interval (months)</label>
                <input
                  type="number"
                  {...register("intervalMonths")}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                />
              </div>
            </div>
            {errors.intervalKm && <p className="text-red-600 text-xs">{errors.intervalKm.message}</p>}

            <div>
              <label className="block text-sm text-slate-600 mb-1">Description</label>
              <textarea
                {...register("description")}
                rows={2}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              />
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 transition-colors disabled:opacity-50"
            >
              {isSubmitting ? "Saving..." : editingRule === "new" ? "Add Rule" : "Save Changes"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default RulesTab;
