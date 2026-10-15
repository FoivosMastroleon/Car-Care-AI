import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { CalendarClock, Gauge, ListChecks, Pencil, Plus, RotateCcw, SlidersHorizontal, Trash2 } from "lucide-react";
import {
  getMaintenanceRules,
  createMaintenanceRule,
  updateMaintenanceRule,
  deleteMaintenanceRule,
  customizeRule,
  resetRule,
} from "@/api/maintenanceRules";
import {
  createMaintenanceRuleSchema,
  type CreateMaintenanceRuleFields,
} from "@/schemas/maintenanceRule";
import { useAuth } from "@/context/AuthProvider";
import type { VehicleMaintenanceRule } from "@/types";
import { formatInterval, ruleKind } from "@/lib/rules";
import Card from "@/components/Card";
import EmptyState from "@/components/EmptyState";
import Modal from "@/components/Modal";
import RuleKindChip from "@/components/RuleKindChip";
import SectionHeader from "@/components/SectionHeader";
import Spinner from "@/components/Spinner";

const toPositiveInt = (value: string) => (value.trim() ? Number(value) : null);

const RulesTab = ({ vehicleId }: { vehicleId: string }) => {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [rules, setRules] = useState<VehicleMaintenanceRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingRule, setEditingRule] = useState<VehicleMaintenanceRule | "new" | null>(null);
  const [customizingRule, setCustomizingRule] = useState<VehicleMaintenanceRule | null>(null);
  const [customKm, setCustomKm] = useState("");
  const [customMonths, setCustomMonths] = useState("");
  const [savingCustom, setSavingCustom] = useState(false);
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

  const defaultRules = rules.filter((rule) => rule.scope === "system");
  const ownRules = rules.filter((rule) => rule.scope === "custom");

  const openAddModal = () => {
    setError(null);
    reset({ ruleName: "", category: "", description: "", intervalKm: "", intervalMonths: "" });
    setEditingRule("new");
  };

  const openEditModal = (rule: VehicleMaintenanceRule) => {
    setError(null);
    reset({
      ruleName: rule.ruleName,
      category: rule.category ?? "",
      description: rule.description ?? "",
      // An admin editing a default rule changes it for everyone, so show the defaults, not this car's override.
      intervalKm: (rule.scope === "system" ? rule.defaultIntervalKm : rule.intervalKm)?.toString() ?? "",
      intervalMonths: (rule.scope === "system" ? rule.defaultIntervalMonths : rule.intervalMonths)?.toString() ?? "",
    });
    setEditingRule(rule);
  };

  const openCustomizeModal = (rule: VehicleMaintenanceRule) => {
    setError(null);
    setCustomKm(rule.intervalKm?.toString() ?? "");
    setCustomMonths(rule.intervalMonths?.toString() ?? "");
    setCustomizingRule(rule);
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

  const onCustomize = async (e: FormEvent) => {
    e.preventDefault();
    if (!customizingRule) return;
    const intervalKm = toPositiveInt(customKm);
    const intervalMonths = toPositiveInt(customMonths);
    const invalid = [intervalKm, intervalMonths].some((v) => v != null && (!Number.isInteger(v) || v <= 0));
    if (invalid || (intervalKm == null && intervalMonths == null)) {
      setError("Enter whole numbers above zero in at least one field.");
      return;
    }

    setError(null);
    setSavingCustom(true);
    try {
      await customizeRule(vehicleId, customizingRule.id, { intervalKm, intervalMonths });
      setCustomizingRule(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to customize rule");
    } finally {
      setSavingCustom(false);
    }
  };

  const handleReset = async (rule: VehicleMaintenanceRule) => {
    const defaults = formatInterval(rule.defaultIntervalKm, rule.defaultIntervalMonths);
    if (!window.confirm(`Go back to the default interval for "${rule.ruleName}" (${defaults})?`)) return;
    setListError(null);
    try {
      await resetRule(vehicleId, rule.id);
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to reset rule");
    }
  };

  const handleDelete = async (rule: VehicleMaintenanceRule) => {
    const warning = rule.scope === "system" ? " This removes it for every vehicle." : "";
    if (!window.confirm(`Delete the rule "${rule.ruleName}"?${warning}`)) return;
    setListError(null);
    try {
      await deleteMaintenanceRule(rule.id);
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to delete rule");
    }
  };

  const intervalChips = (rule: VehicleMaintenanceRule) => (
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
    </div>
  );

  const editButtons = (rule: VehicleMaintenanceRule, label: string) => (
    <div className="flex shrink-0 gap-1">
      <button onClick={() => openEditModal(rule)} className="icon-btn" aria-label={label} title={label}>
        <Pencil size={15} />
      </button>
      <button onClick={() => handleDelete(rule)} className="icon-btn hover:text-rose-400" aria-label="Delete rule">
        <Trash2 size={15} />
      </button>
    </div>
  );

  return (
    <div>
      <SectionHeader
        title="Maintenance rules"
        subtitle="Default rules apply to every car with this fuel type. Customize their intervals for this car, or add your own for anything else."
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
        <div className="space-y-8">
          {defaultRules.length > 0 && (
            <section>
              <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted">Default rules</h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {defaultRules.map((rule) => (
                  <Card key={rule.id} className="flex flex-col gap-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <h3 className="font-medium text-fg">{rule.ruleName}</h3>
                        {rule.category && <p className="text-xs capitalize text-muted">{rule.category}</p>}
                      </div>
                      {isAdmin ? editButtons(rule, "Edit for every vehicle") : <RuleKindChip kind={ruleKind(rule)} />}
                    </div>

                    {intervalChips(rule)}
                    {rule.isCustomized && (
                      <p className="text-xs text-faint">
                        Default: {formatInterval(rule.defaultIntervalKm, rule.defaultIntervalMonths)}
                      </p>
                    )}
                    {rule.description && <p className="text-sm text-fg-soft">{rule.description}</p>}

                    <div className="mt-auto flex flex-wrap gap-2 border-t border-line pt-3">
                      <button onClick={() => openCustomizeModal(rule)} className="btn btn-secondary btn-sm">
                        <SlidersHorizontal size={14} /> {rule.isCustomized ? "Change interval" : "Customize"}
                      </button>
                      {rule.isCustomized && (
                        <button onClick={() => handleReset(rule)} className="btn btn-ghost btn-sm">
                          <RotateCcw size={14} /> Reset to default
                        </button>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            </section>
          )}

          {ownRules.length > 0 && (
            <section>
              <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted">Your rules</h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {ownRules.map((rule) => (
                  <Card key={rule.id} className="flex flex-col gap-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <h3 className="font-medium text-fg">{rule.ruleName}</h3>
                        {rule.category && <p className="text-xs capitalize text-muted">{rule.category}</p>}
                      </div>
                      {editButtons(rule, "Edit rule")}
                    </div>
                    {intervalChips(rule)}
                    {rule.description && <p className="text-sm text-fg-soft">{rule.description}</p>}
                  </Card>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {customizingRule && (
        <Modal title={`Customize "${customizingRule.ruleName}"`} onClose={() => setCustomizingRule(null)}>
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={onCustomize} className="flex flex-col gap-4">
            <p className="text-sm text-fg-soft">
              Set how often this car needs it. Other cars keep the default (
              {formatInterval(customizingRule.defaultIntervalKm, customizingRule.defaultIntervalMonths)}). Your
              service history stays linked to this rule.
            </p>
            <div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Every (km)</label>
                  <input
                    type="number"
                    min={1}
                    value={customKm}
                    onChange={(e) => setCustomKm(e.target.value)}
                    placeholder={customizingRule.defaultIntervalKm?.toString() ?? ""}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Every (months)</label>
                  <input
                    type="number"
                    min={1}
                    value={customMonths}
                    onChange={(e) => setCustomMonths(e.target.value)}
                    placeholder={customizingRule.defaultIntervalMonths?.toString() ?? ""}
                    className="input"
                  />
                </div>
              </div>
              <p className="mt-1 text-xs text-faint">Fill in one or both. Whichever comes first wins.</p>
            </div>
            <button type="submit" disabled={savingCustom} className="btn btn-primary mt-2 w-full py-2.5">
              {savingCustom ? "Saving..." : "Save for this car"}
            </button>
          </form>
        </Modal>
      )}

      {editingRule && (
        <Modal
          title={
            editingRule === "new"
              ? "Add maintenance rule"
              : editingRule.scope === "system"
                ? "Edit default rule (all vehicles)"
                : "Edit maintenance rule"
          }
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
