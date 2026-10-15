import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Building2, Calendar, FileText, Gauge, Paperclip, Pencil, Plus, Trash2, Wrench, X } from "lucide-react";
import {
  getMaintenanceRecords,
  createMaintenanceRecord,
  updateMaintenanceRecord,
  deleteMaintenanceRecord,
  uploadMaintenanceRecordReceipt,
  deleteMaintenanceRecordReceipt,
} from "@/api/maintenanceRecords";
import { getMaintenanceRules } from "@/api/maintenanceRules";
import {
  createMaintenanceRecordSchema,
  type CreateMaintenanceRecordFields,
} from "@/schemas/maintenanceRecord";
import type { MaintenanceRecord, VehicleMaintenanceRule } from "@/types";
import { formatInterval, ruleKind } from "@/lib/rules";
import RuleKindChip from "@/components/RuleKindChip";
import EmptyState from "@/components/EmptyState";
import LoadMore from "@/components/LoadMore";
import Modal from "@/components/Modal";
import SectionHeader from "@/components/SectionHeader";
import Spinner from "@/components/Spinner";
import { usePagedList } from "@/lib/usePagedList";

const today = () => new Date().toLocaleDateString("en-CA");
const toNull = (value?: string) => (value ? value : null);

type Props = {
  vehicleId: string;
  onRecordsChange?: () => void;
  // When set, the "Log service" form opens with this rule already chosen.
  logRuleId?: string | null;
  onLogRuleHandled?: () => void;
};

const RecordsTab = ({ vehicleId, onRecordsChange, logRuleId, onLogRuleHandled }: Props) => {
  const {
    items: records,
    total,
    loading,
    loadingMore,
    error: loadError,
    loadMore,
    reload,
  } = usePagedList((page, pageSize) => getMaintenanceRecords(vehicleId, { page, pageSize }), vehicleId);
  const [rules, setRules] = useState<VehicleMaintenanceRule[]>([]);
  const [editingRecord, setEditingRecord] = useState<MaintenanceRecord | "new" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [uploadingId, setUploadingId] = useState<string | null>(null);
  const receiptInputRef = useRef<HTMLInputElement>(null);
  const receiptTargetId = useRef<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateMaintenanceRecordFields>({
    resolver: zodResolver(createMaintenanceRecordSchema),
  });

  useEffect(() => {
    getMaintenanceRules(vehicleId).then(setRules);
  }, [vehicleId]);

  // Coming from "Log last service": wait for the rules, then open the form with that rule picked.
  useEffect(() => {
    if (!logRuleId) return;
    const rule = rules.find((r) => r.id === logRuleId);
    if (!rule) return;
    openAddModal(rule);
    onLogRuleHandled?.();
    // Runs only when a new request arrives or the rules finish loading, not on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [logRuleId, rules]);

  const findRule = (ruleId: string | null) => (ruleId ? rules.find((r) => r.id === ruleId) ?? null : null);
  const ruleOption = (rule: VehicleMaintenanceRule) =>
    [rule.ruleName, formatInterval(rule.intervalKm, rule.intervalMonths)].filter(Boolean).join(" · ");
  const defaultRules = rules.filter((rule) => rule.scope === "system");
  const ownRules = rules.filter((rule) => rule.scope === "custom");

  const openAddModal = (rule?: VehicleMaintenanceRule) => {
    setError(null);
    reset({
      ruleId: rule?.id ?? "",
      title: rule?.ruleName ?? "",
      description: "",
      serviceDate: today(),
      mileageAtService: undefined,
      cost: "",
      workshop: "",
      notes: "",
    });
    setEditingRecord("new");
  };

  const openEditModal = (record: MaintenanceRecord) => {
    setError(null);
    reset({
      ruleId: record.ruleId ?? "",
      title: record.title,
      description: record.description ?? "",
      serviceDate: record.serviceDate,
      mileageAtService: record.mileageAtService,
      cost: record.cost ?? "",
      workshop: record.workshop ?? "",
      notes: record.notes ?? "",
    });
    setEditingRecord(record);
  };

  const onSubmit = async (data: CreateMaintenanceRecordFields) => {
    setError(null);
    const payload = {
      ruleId: toNull(data.ruleId),
      title: data.title,
      description: toNull(data.description),
      serviceDate: data.serviceDate,
      mileageAtService: data.mileageAtService,
      cost: toNull(data.cost),
      workshop: toNull(data.workshop),
      notes: toNull(data.notes),
    };
    try {
      if (editingRecord && editingRecord !== "new") {
        await updateMaintenanceRecord(editingRecord.id, payload);
      } else {
        await createMaintenanceRecord(vehicleId, payload);
      }
      setEditingRecord(null);
      await reload();
      onRecordsChange?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save record");
    }
  };

  const handleDelete = async (record: MaintenanceRecord) => {
    if (!window.confirm(`Delete the record "${record.title}"?`)) return;
    setListError(null);
    try {
      await deleteMaintenanceRecord(record.id);
      await reload();
      onRecordsChange?.();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to delete record");
    }
  };

  const triggerReceiptUpload = (id: string) => {
    receiptTargetId.current = id;
    receiptInputRef.current?.click();
  };

  const handleReceiptSelected = async (file: File) => {
    const id = receiptTargetId.current;
    if (!id) return;
    setUploadingId(id);
    setListError(null);
    try {
      await uploadMaintenanceRecordReceipt(id, file);
      await reload();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Receipt upload failed");
    } finally {
      setUploadingId(null);
    }
  };

  const handleRemoveReceipt = async (id: string) => {
    setListError(null);
    try {
      await deleteMaintenanceRecordReceipt(id);
      await reload();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to remove receipt");
    }
  };

  return (
    <div>
      <SectionHeader
        title="Service history"
        subtitle="Every service, repair and inspection, newest first."
        action={
          <button onClick={() => openAddModal()} className="btn btn-primary">
            <Plus size={16} /> Log service
          </button>
        }
      />

      {(listError || loadError) && <p className="alert-error mb-4">{listError ?? loadError}</p>}

      <input
        ref={receiptInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp,application/pdf"
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) handleReceiptSelected(file);
          e.target.value = "";
        }}
      />

      {loading ? (
        <Spinner />
      ) : records.length === 0 ? (
        <EmptyState
          icon={Wrench}
          title="No services logged yet"
          text="Log a service and the maintenance status updates automatically."
        />
      ) : (
        <ol className="relative space-y-4 border-l border-line pl-6">
          {records.map((record) => (
            <li key={record.id} className="relative">
              <span className="absolute -left-[31px] top-5 h-3 w-3 rounded-full border-2 border-bg bg-brand-400 ring-4 ring-brand-500/15" />
              <div className="card">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h3 className="font-medium text-fg">{record.title}</h3>
                    {findRule(record.ruleId) && (
                      <div className="mt-1 flex flex-wrap items-center gap-1.5">
                        <span className="chip bg-brand-500/10 text-brand-300 ring-1 ring-inset ring-brand-500/20">
                          {findRule(record.ruleId)!.ruleName}
                        </span>
                        <RuleKindChip kind={ruleKind(findRule(record.ruleId)!)} />
                      </div>
                    )}
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    {record.cost != null && (
                      <span className="mr-2 text-base font-semibold text-fg">{Number(record.cost).toFixed(2)}</span>
                    )}
                    <button onClick={() => openEditModal(record)} className="icon-btn" aria-label="Edit record">
                      <Pencil size={15} />
                    </button>
                    <button
                      onClick={() => handleDelete(record)}
                      className="icon-btn hover:text-rose-400"
                      aria-label="Delete record"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted">
                  <span className="flex items-center gap-1.5">
                    <Calendar size={14} /> {new Date(record.serviceDate).toLocaleDateString()}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Gauge size={14} /> {record.mileageAtService.toLocaleString()} km
                  </span>
                  {record.workshop && (
                    <span className="flex items-center gap-1.5">
                      <Building2 size={14} /> {record.workshop}
                    </span>
                  )}
                </div>

                {(record.description || record.notes) && (
                  <p className="mt-3 text-sm text-fg-soft">{[record.description, record.notes].filter(Boolean).join(" · ")}</p>
                )}

                <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-3">
                  {record.receiptUrl && (
                    <>
                      <a href={record.receiptUrl} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm">
                        <FileText size={14} /> View receipt
                      </a>
                      <button
                        onClick={() => handleRemoveReceipt(record.id)}
                        className="btn btn-ghost btn-sm hover:text-rose-400"
                      >
                        <X size={14} /> Remove
                      </button>
                    </>
                  )}
                  <button
                    onClick={() => triggerReceiptUpload(record.id)}
                    disabled={uploadingId === record.id}
                    className="btn btn-ghost btn-sm"
                  >
                    <Paperclip size={14} />
                    {uploadingId === record.id ? "Uploading..." : record.receiptUrl ? "Replace receipt" : "Attach receipt"}
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}

      {!loading && <LoadMore shown={records.length} total={total} loading={loadingMore} onLoadMore={loadMore} />}

      {editingRecord && (
        <Modal
          title={editingRecord === "new" ? "Log service" : "Edit service"}
          onClose={() => setEditingRecord(null)}
        >
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <div>
              <label className="label">What was done</label>
              <input {...register("title")} placeholder="e.g. Oil and filter change" className="input" />
              {errors.title && <p className="field-error">{errors.title.message}</p>}
            </div>

            <div>
              <label className="label">Maintenance rule (optional)</label>
              <select {...register("ruleId")} className="input">
                <option value="">No rule</option>
                {defaultRules.length > 0 && (
                  <optgroup label="Default rules">
                    {defaultRules.map((rule) => (
                      <option key={rule.id} value={rule.id}>
                        {ruleOption(rule)}
                        {rule.isCustomized ? " (customized)" : ""}
                      </option>
                    ))}
                  </optgroup>
                )}
                {ownRules.length > 0 && (
                  <optgroup label="Your rules">
                    {ownRules.map((rule) => (
                      <option key={rule.id} value={rule.id}>
                        {ruleOption(rule)}
                      </option>
                    ))}
                  </optgroup>
                )}
              </select>
              <p className="mt-1 text-xs text-faint">Linking a rule resets its countdown.</p>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Date</label>
                <input type="date" max={today()} {...register("serviceDate")} className="input" />
                {errors.serviceDate && <p className="field-error">{errors.serviceDate.message}</p>}
              </div>
              <div>
                <label className="label">Mileage (km)</label>
                <input type="number" {...register("mileageAtService")} className="input" />
                {errors.mileageAtService && <p className="field-error">{errors.mileageAtService.message}</p>}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Cost</label>
                <input inputMode="decimal" {...register("cost")} placeholder="0.00" className="input" />
                {errors.cost && <p className="field-error">{errors.cost.message}</p>}
              </div>
              <div>
                <label className="label">Workshop</label>
                <input {...register("workshop")} className="input" />
              </div>
            </div>
            {editingRecord === "new" && (
              <p className="-mt-2 text-xs text-faint">If you enter a cost, it's also added to Expenses automatically.</p>
            )}

            <div>
              <label className="label">Notes</label>
              <textarea {...register("notes")} rows={2} className="input resize-none" />
              {errors.notes && <p className="field-error">{errors.notes.message}</p>}
            </div>

            <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
              {isSubmitting ? "Saving..." : editingRecord === "new" ? "Log service" : "Save changes"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default RecordsTab;
