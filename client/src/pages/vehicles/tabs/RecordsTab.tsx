import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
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
import type { MaintenanceRecord, MaintenanceRule } from "@/types";
import Card from "@/components/Card";
import Modal from "@/components/Modal";

const today = () => new Date().toLocaleDateString("en-CA");
const toNull = (value?: string) => (value ? value : null);

const RecordsTab = ({ vehicleId }: { vehicleId: string }) => {
  const [records, setRecords] = useState<MaintenanceRecord[]>([]);
  const [rules, setRules] = useState<MaintenanceRule[]>([]);
  const [loading, setLoading] = useState(true);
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

  const load = async () => {
    setLoading(true);
    try {
      const [recordData, ruleData] = await Promise.all([
        getMaintenanceRecords(vehicleId),
        getMaintenanceRules(vehicleId),
      ]);
      setRecords(recordData);
      setRules(ruleData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [vehicleId]);

  const ruleName = (ruleId: string | null) =>
    ruleId ? rules.find((r) => r.id === ruleId)?.ruleName ?? null : null;

  const openAddModal = () => {
    setError(null);
    reset({
      ruleId: "",
      title: "",
      description: "",
      serviceDate: today(),
      mileageAtService: 0,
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
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save record");
    }
  };

  const handleDelete = async (record: MaintenanceRecord) => {
    if (!window.confirm(`Delete the record "${record.title}"?`)) return;
    setListError(null);
    try {
      await deleteMaintenanceRecord(record.id);
      await load();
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
      await load();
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
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to remove receipt");
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-slate-900">Maintenance Records</h2>
        <button
          onClick={openAddModal}
          className="px-4 py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 transition-colors"
        >
          + Log Record
        </button>
      </div>

      {listError && <p className="text-red-600 text-sm mb-4">{listError}</p>}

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
        <p className="text-slate-500 text-sm">Loading...</p>
      ) : records.length === 0 ? (
        <Card>
          <p className="text-slate-500 text-sm">No records logged yet.</p>
        </Card>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {records.map((record) => (
            <Card key={record.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-medium text-slate-900">{record.title}</h3>
                  {ruleName(record.ruleId) && (
                    <p className="text-xs text-slate-400 mt-0.5">Rule: {ruleName(record.ruleId)}</p>
                  )}
                </div>
                <div className="flex gap-2 text-sm">
                  <button onClick={() => openEditModal(record)} className="text-slate-400 hover:text-brand-600">
                    Edit
                  </button>
                  <button onClick={() => handleDelete(record)} className="text-slate-400 hover:text-red-600">
                    Delete
                  </button>
                </div>
              </div>
              <p className="text-sm text-slate-500 mt-1">
                {new Date(record.serviceDate).toLocaleDateString()} &middot;{" "}
                {record.mileageAtService.toLocaleString()} km
                {record.cost != null && <> &middot; {Number(record.cost).toFixed(2)}</>}
              </p>
              {record.workshop && <p className="text-sm text-slate-500">{record.workshop}</p>}
              {record.description && <p className="text-sm text-slate-600 mt-2">{record.description}</p>}
              {record.notes && <p className="text-sm text-slate-600 mt-2">{record.notes}</p>}

              <div className="flex items-center gap-3 mt-2">
                {record.receiptUrl && (
                  <>
                    <a
                      href={record.receiptUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="text-sm text-brand-600 hover:underline"
                    >
                      View receipt
                    </a>
                    <button
                      onClick={() => handleRemoveReceipt(record.id)}
                      className="text-sm text-slate-400 hover:text-red-600"
                    >
                      Remove
                    </button>
                  </>
                )}
                <button
                  onClick={() => triggerReceiptUpload(record.id)}
                  disabled={uploadingId === record.id}
                  className="text-sm text-slate-500 hover:text-brand-600 disabled:opacity-50"
                >
                  {uploadingId === record.id
                    ? "Uploading..."
                    : record.receiptUrl
                      ? "Replace receipt"
                      : "Add receipt"}
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {editingRecord && (
        <Modal
          title={editingRecord === "new" ? "Log Maintenance Record" : "Edit Maintenance Record"}
          onClose={() => setEditingRecord(null)}
        >
          {error && <p className="text-red-600 text-sm mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <div>
              <label className="block text-sm text-slate-600 mb-1">Title</label>
              <input
                {...register("title")}
                placeholder="e.g. Oil and filter change"
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              />
              {errors.title && <p className="text-red-600 text-xs mt-1">{errors.title.message}</p>}
            </div>

            <div>
              <label className="block text-sm text-slate-600 mb-1">Maintenance rule (optional)</label>
              <select
                {...register("ruleId")}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              >
                <option value="">No rule</option>
                {rules.map((rule) => (
                  <option key={rule.id} value={rule.id}>
                    {rule.ruleName}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-slate-600 mb-1">Date</label>
                <input
                  type="date"
                  max={today()}
                  {...register("serviceDate")}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                />
                {errors.serviceDate && (
                  <p className="text-red-600 text-xs mt-1">{errors.serviceDate.message}</p>
                )}
              </div>
              <div>
                <label className="block text-sm text-slate-600 mb-1">Mileage (km)</label>
                <input
                  type="number"
                  {...register("mileageAtService")}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                />
                {errors.mileageAtService && (
                  <p className="text-red-600 text-xs mt-1">{errors.mileageAtService.message}</p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-slate-600 mb-1">Cost</label>
                <input
                  inputMode="decimal"
                  {...register("cost")}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                />
                {errors.cost && <p className="text-red-600 text-xs mt-1">{errors.cost.message}</p>}
              </div>
              <div>
                <label className="block text-sm text-slate-600 mb-1">Workshop</label>
                <input
                  {...register("workshop")}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm text-slate-600 mb-1">Notes</label>
              <textarea
                {...register("notes")}
                rows={2}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              />
              {errors.notes && <p className="text-red-600 text-xs mt-1">{errors.notes.message}</p>}
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 transition-colors disabled:opacity-50"
            >
              {isSubmitting ? "Saving..." : editingRecord === "new" ? "Log Record" : "Save Changes"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default RecordsTab;
