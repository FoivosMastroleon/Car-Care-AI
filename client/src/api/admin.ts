import axiosInstance from "@/lib/axiosInstance";
import type { MaintenanceRuleInput } from "@/api/maintenanceRules";
import type { AdminCreateUserFields } from "@/schemas/auth";
import type { AdminStats, MaintenanceRule, User, UserRole, Vehicle } from "@/types";

export const getAdminStats = () => axiosInstance.get<AdminStats>("/admin/stats").then((r) => r.data);

export const getAllUsers = () => axiosInstance.get<User[]>("/admin/users").then((r) => r.data);

export const createUser = (data: AdminCreateUserFields) =>
  axiosInstance.post<User>("/admin/users", data).then((r) => r.data);

export const updateUserRole = (userId: string, role: UserRole) =>
  axiosInstance.patch<User>(`/admin/users/${userId}/role`, { role }).then((r) => r.data);

export const getAllVehicles = () => axiosInstance.get<Vehicle[]>("/admin/vehicles").then((r) => r.data);

export const getAllRules = () => axiosInstance.get<MaintenanceRule[]>("/admin/maintenance-rules").then((r) => r.data);

// System rules are created on the shared rules endpoint; the backend only lets admins use it.
export const createSystemRule = (data: MaintenanceRuleInput & { fuelType: string | null }) =>
  axiosInstance.post<MaintenanceRule>("/maintenance-rules", data).then((r) => r.data);
