import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  Car,
  CircleDollarSign,
  Droplets,
  FileText,
  Fuel,
  Landmark,
  LifeBuoy,
  Paperclip,
  ParkingSquare,
  Pencil,
  Plus,
  Receipt,
  ShieldCheck,
  SearchCheck,
  Siren,
  Trash2,
  Wrench,
  X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import {
  getExpenses,
  createExpense,
  updateExpense,
  deleteExpense,
  uploadExpenseReceipt,
  deleteExpenseReceipt,
} from "@/api/expenses";
import { getMaintenanceRecords } from "@/api/maintenanceRecords";
import { createExpenseSchema, EXPENSE_CATEGORIES, type CreateExpenseFields } from "@/schemas/expense";
import type { Expense, ExpenseCategory, MaintenanceRecord } from "@/types";
import Card from "@/components/Card";
import EmptyState from "@/components/EmptyState";
import Modal from "@/components/Modal";
import SectionHeader from "@/components/SectionHeader";
import Spinner from "@/components/Spinner";

const CATEGORY_ICONS: Record<ExpenseCategory, LucideIcon> = {
  fuel: Fuel,
  maintenance: Wrench,
  insurance: ShieldCheck,
  tax: Landmark,
  tolls: CircleDollarSign,
  parking: ParkingSquare,
  inspection: SearchCheck,
  washing: Droplets,
  parts: Car,
  fines: Siren,
  roadside_assistance: LifeBuoy,
  other: Receipt,
};

const today = () => new Date().toLocaleDateString("en-CA");
const formatCategory = (category: string) => category.replace(/_/g, " ");

const ExpensesTab = ({ vehicleId }: { vehicleId: string }) => {
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [records, setRecords] = useState<MaintenanceRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingExpense, setEditingExpense] = useState<Expense | "new" | null>(null);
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
  } = useForm<CreateExpenseFields>({
    resolver: zodResolver(createExpenseSchema),
  });

  const load = async () => {
    setLoading(true);
    try {
      const [expenseData, recordData] = await Promise.all([
        getExpenses(vehicleId),
        getMaintenanceRecords(vehicleId),
      ]);
      setExpenses(expenseData);
      setRecords(recordData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [vehicleId]);

  const recordTitle = (recordId: string | null) =>
    recordId ? records.find((r) => r.id === recordId)?.title ?? null : null;

  const openAddModal = () => {
    setError(null);
    reset({ category: "fuel", amount: "", date: today(), description: "", maintenanceRecordId: "" });
    setEditingExpense("new");
  };

  const openEditModal = (expense: Expense) => {
    setError(null);
    reset({
      category: expense.category,
      amount: expense.amount,
      date: expense.date,
      description: expense.description ?? "",
      maintenanceRecordId: expense.maintenanceRecordId ?? "",
    });
    setEditingExpense(expense);
  };

  const onSubmit = async (data: CreateExpenseFields) => {
    setError(null);
    const payload = {
      category: data.category,
      amount: data.amount,
      date: data.date,
      description: data.description || null,
      maintenanceRecordId: data.maintenanceRecordId || null,
    };
    try {
      if (editingExpense && editingExpense !== "new") {
        await updateExpense(vehicleId, editingExpense.id, payload);
      } else {
        await createExpense(vehicleId, payload);
      }
      setEditingExpense(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save expense");
    }
  };

  const handleDelete = async (expense: Expense) => {
    if (!window.confirm("Delete this expense?")) return;
    setListError(null);
    try {
      await deleteExpense(vehicleId, expense.id);
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to delete expense");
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
      await uploadExpenseReceipt(vehicleId, id, file);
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
      await deleteExpenseReceipt(vehicleId, id);
      await load();
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to remove receipt");
    }
  };

  const total = expenses.reduce((sum, e) => sum + Number(e.amount), 0);
  const byCategory = Object.entries(
    expenses.reduce<Record<string, number>>((acc, e) => {
      acc[e.category] = (acc[e.category] ?? 0) + Number(e.amount);
      return acc;
    }, {})
  ).sort((a, b) => b[1] - a[1]);

  return (
    <div>
      <SectionHeader
        title="Expenses"
        subtitle="Fuel, insurance, repairs and everything else this car costs."
        action={
          <button onClick={openAddModal} className="btn btn-primary">
            <Plus size={16} /> Add expense
          </button>
        }
      />

      {listError && <p className="alert-error mb-4">{listError}</p>}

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
      ) : expenses.length === 0 ? (
        <EmptyState icon={Receipt} title="No expenses yet" text="Add fuel, insurance, parts and more to see where the money goes." />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Card className="h-fit lg:order-2">
            <p className="text-xs uppercase tracking-wide text-muted">Total spent</p>
            <p className="mt-1 text-3xl font-semibold text-fg">{total.toFixed(2)}</p>
            <div className="mt-5 space-y-3">
              {byCategory.map(([category, amount]) => (
                <div key={category}>
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="capitalize text-fg-soft">{formatCategory(category)}</span>
                    <span className="text-muted">{amount.toFixed(2)}</span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-surface-3">
                    <div
                      className="h-full rounded-full bg-linear-to-r from-brand-500 to-cyan-400"
                      style={{ width: `${(amount / total) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <div className="card divide-y divide-line p-0 lg:order-1 lg:col-span-2">
            {expenses.map((expense) => {
              const Icon = CATEGORY_ICONS[expense.category];
              return (
                <div key={expense.id} className="flex items-start gap-4 p-4">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-surface-3 text-brand-400">
                    <Icon size={18} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="font-medium capitalize text-fg">{formatCategory(expense.category)}</p>
                        <p className="text-xs text-muted">
                          {new Date(expense.date).toLocaleDateString()}
                          {expense.description && ` · ${expense.description}`}
                        </p>
                      </div>
                      <p className="shrink-0 font-semibold text-fg">{Number(expense.amount).toFixed(2)}</p>
                    </div>

                    {recordTitle(expense.maintenanceRecordId) && (
                      <span className="chip mt-2 bg-brand-500/10 text-brand-300 ring-1 ring-inset ring-brand-500/20">
                        <Wrench size={11} />
                        {expense.createdFromRecord ? "Auto from service" : "Service"}: {recordTitle(expense.maintenanceRecordId)}
                      </span>
                    )}

                    <div className="mt-2 flex flex-wrap items-center gap-1">
                      {expense.receiptUrl && (
                        <>
                          <a href={expense.receiptUrl} target="_blank" rel="noreferrer" className="btn btn-ghost btn-sm text-brand-400">
                            <FileText size={14} /> Receipt
                          </a>
                          <button
                            onClick={() => handleRemoveReceipt(expense.id)}
                            className="btn btn-ghost btn-sm hover:text-rose-400"
                          >
                            <X size={14} /> Remove
                          </button>
                        </>
                      )}
                      <button
                        onClick={() => triggerReceiptUpload(expense.id)}
                        disabled={uploadingId === expense.id}
                        className="btn btn-ghost btn-sm"
                      >
                        <Paperclip size={14} />
                        {uploadingId === expense.id ? "Uploading..." : expense.receiptUrl ? "Replace" : "Attach receipt"}
                      </button>
                      <span className="flex-1" />
                      <button onClick={() => openEditModal(expense)} className="icon-btn" aria-label="Edit expense">
                        <Pencil size={15} />
                      </button>
                      <button
                        onClick={() => handleDelete(expense)}
                        className="icon-btn hover:text-rose-400"
                        aria-label="Delete expense"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {editingExpense && (
        <Modal title={editingExpense === "new" ? "Add expense" : "Edit expense"} onClose={() => setEditingExpense(null)}>
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <div>
              <label className="label">Category</label>
              <select {...register("category")} className="input capitalize">
                {EXPENSE_CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {formatCategory(category)}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Amount</label>
                <input inputMode="decimal" {...register("amount")} placeholder="0.00" className="input" />
                {errors.amount && <p className="field-error">{errors.amount.message}</p>}
              </div>
              <div>
                <label className="label">Date</label>
                <input type="date" {...register("date")} className="input" />
                {errors.date && <p className="field-error">{errors.date.message}</p>}
              </div>
            </div>

            <div>
              <label className="label">Linked service (optional)</label>
              <select {...register("maintenanceRecordId")} className="input">
                <option value="">None</option>
                {records.map((record) => (
                  <option key={record.id} value={record.id}>
                    {record.title} ({new Date(record.serviceDate).toLocaleDateString()})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="label">Description (optional)</label>
              <input {...register("description")} className="input" />
              {errors.description && <p className="field-error">{errors.description.message}</p>}
            </div>

            <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
              {isSubmitting ? "Saving..." : editingExpense === "new" ? "Add expense" : "Save changes"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default ExpensesTab;
