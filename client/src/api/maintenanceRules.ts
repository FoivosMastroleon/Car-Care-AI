import axiosInstance from "@/lib/axiosInstance";
import type { MaintenanceRule } from "@/types";

export type MaintenanceRuleInput = {
  ruleName: string;
  category: string;
  description: string | null;
  intervalKm: number | null;
  intervalMonths: number | null;
};

export const getMaintenanceRules = (vehicleId: string) =>
  axiosInstance
    .get<MaintenanceRule[]>(`/vehicles/${vehicleId}/maintenance-rules`)
    .then((r) => r.data);

export const createMaintenanceRule = (vehicleId: string, data: MaintenanceRuleInput) =>
  axiosInstance
    .post<MaintenanceRule>(`/vehicles/${vehicleId}/maintenance-rules`, data)
    .then((r) => r.data);

export const updateMaintenanceRule = (id: string, data: Partial<MaintenanceRuleInput>) =>
  axiosInstance.patch<MaintenanceRule>(`/maintenance-rules/${id}`, data).then((r) => r.data);

export const deleteMaintenanceRule = (id: string) => axiosInstance.delete(`/maintenance-rules/${id}`);
