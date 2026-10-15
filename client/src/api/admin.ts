import axiosInstance from "@/lib/axiosInstance";
import type { MaintenanceRuleInput } from "@/api/maintenanceRules";
import type { AdminCreateUserFields } from "@/schemas/auth";
import type { AdminStats, AdminVehicle, MaintenanceRule, Page, PageParams, User, UserRole } from "@/types";

export const getAdminStats = () => axiosInstance.get<AdminStats>("/admin/stats").then((r) => r.data);

export const getUsers = (params: PageParams = {}) =>
  axiosInstance.get<Page<User>>("/admin/users", { params }).then((r) => r.data);

export const createUser = (data: AdminCreateUserFields) =>
  axiosInstance.post<User>("/admin/users", data).then((r) => r.data);

export const updateUserRole = (userId: string, role: UserRole) =>
  axiosInstance.patch<User>(`/admin/users/${userId}/role`, { role }).then((r) => r.data);

export const getVehicles = (params: PageParams = {}) =>
  axiosInstance.get<Page<AdminVehicle>>("/admin/vehicles", { params }).then((r) => r.data);

export const getSystemRules = () =>
  axiosInstance.get<MaintenanceRule[]>("/admin/maintenance-rules", { params: { scope: "system" } }).then((r) => r.data);

// System rules are created on the shared rules endpoint; the backend only lets admins use it.
export const createSystemRule = (data: MaintenanceRuleInput & { fuelType: string | null }) =>
  axiosInstance.post<MaintenanceRule>("/maintenance-rules", data).then((r) => r.data);
