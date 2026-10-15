import axiosInstance from "@/lib/axiosInstance";
import type { MaintenanceRule, VehicleMaintenanceRule } from "@/types";

export type MaintenanceRuleInput = {
  ruleName: string;
  category: string;
  description: string | null;
  intervalKm: number | null;
  intervalMonths: number | null;
  // Only for system rules; null means every fuel type.
  fuelTypes?: string[] | null;
};

export type RuleIntervals = {
  intervalKm: number | null;
  intervalMonths: number | null;
};

export const getMaintenanceRules = (vehicleId: string) =>
  axiosInstance
    .get<VehicleMaintenanceRule[]>(`/vehicles/${vehicleId}/maintenance-rules`)
    .then((r) => r.data);

// Use different intervals for a default rule on this vehicle only.
export const customizeRule = (vehicleId: string, ruleId: string, data: RuleIntervals) =>
  axiosInstance
    .put<VehicleMaintenanceRule>(`/vehicles/${vehicleId}/maintenance-rules/${ruleId}/override`, data)
    .then((r) => r.data);

export const resetRule = (vehicleId: string, ruleId: string) =>
  axiosInstance
    .delete<VehicleMaintenanceRule>(`/vehicles/${vehicleId}/maintenance-rules/${ruleId}/override`)
    .then((r) => r.data);

export const createMaintenanceRule = (vehicleId: string, data: MaintenanceRuleInput) =>
  axiosInstance
    .post<MaintenanceRule>(`/vehicles/${vehicleId}/maintenance-rules`, data)
    .then((r) => r.data);

export const updateMaintenanceRule = (id: string, data: Partial<MaintenanceRuleInput>) =>
  axiosInstance.patch<MaintenanceRule>(`/maintenance-rules/${id}`, data).then((r) => r.data);

export const deleteMaintenanceRule = (id: string) => axiosInstance.delete(`/maintenance-rules/${id}`);
