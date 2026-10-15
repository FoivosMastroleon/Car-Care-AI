import axiosInstance from "@/lib/axiosInstance";
import type { Expense, ExpenseSummary, Page, PageParams } from "@/types";

export type ExpenseInput = {
  category: Expense["category"];
  amount: string;
  date: string;
  description: string | null;
  maintenanceRecordId: string | null;
};

export const getExpenses = (vehicleId: string, params: PageParams = {}) =>
  axiosInstance.get<Page<Expense>>(`/vehicles/${vehicleId}/expenses`, { params }).then((r) => r.data);

export const getExpenseSummary = (vehicleId: string) =>
  axiosInstance.get<ExpenseSummary>(`/vehicles/${vehicleId}/expenses/summary`).then((r) => r.data);

export const createExpense = (vehicleId: string, data: ExpenseInput) =>
  axiosInstance.post<Expense>(`/vehicles/${vehicleId}/expenses`, data).then((r) => r.data);

export const updateExpense = (vehicleId: string, id: string, data: Partial<ExpenseInput>) =>
  axiosInstance.patch<Expense>(`/vehicles/${vehicleId}/expenses/${id}`, data).then((r) => r.data);

export const deleteExpense = (vehicleId: string, id: string) =>
  axiosInstance.delete(`/vehicles/${vehicleId}/expenses/${id}`);

export const uploadExpenseReceipt = (vehicleId: string, id: string, file: File) => {
  const formData = new FormData();
  formData.append("file", file);
  return axiosInstance
    .put<Expense>(`/vehicles/${vehicleId}/expenses/${id}/receipt`, formData)
    .then((r) => r.data);
};

export const deleteExpenseReceipt = (vehicleId: string, id: string) =>
  axiosInstance.delete<Expense>(`/vehicles/${vehicleId}/expenses/${id}/receipt`).then((r) => r.data);
