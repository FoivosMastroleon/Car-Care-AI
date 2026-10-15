import axiosInstance from "@/lib/axiosInstance";
import type { MaintenanceRecord, Page, PageParams } from "@/types";

export type MaintenanceRecordInput = {
  ruleId: string | null;
  title: string;
  description: string | null;
  serviceDate: string;
  mileageAtService: number;
  cost: string | null;
  workshop: string | null;
  notes: string | null;
};

export const getMaintenanceRecords = (vehicleId: string, params: PageParams = {}) =>
  axiosInstance
    .get<Page<MaintenanceRecord>>(`/vehicles/${vehicleId}/maintenance-records`, { params })
    .then((r) => r.data);

export const createMaintenanceRecord = (vehicleId: string, data: MaintenanceRecordInput) =>
  axiosInstance
    .post<MaintenanceRecord>(`/vehicles/${vehicleId}/maintenance-records`, data)
    .then((r) => r.data);

export const updateMaintenanceRecord = (id: string, data: Partial<MaintenanceRecordInput>) =>
  axiosInstance.patch<MaintenanceRecord>(`/maintenance-records/${id}`, data).then((r) => r.data);

export const deleteMaintenanceRecord = (id: string) => axiosInstance.delete(`/maintenance-records/${id}`);

export const uploadMaintenanceRecordReceipt = (id: string, file: File) => {
  const formData = new FormData();
  formData.append("file", file);
  return axiosInstance
    .put<MaintenanceRecord>(`/maintenance-records/${id}/receipt`, formData)
    .then((r) => r.data);
};

export const deleteMaintenanceRecordReceipt = (id: string) =>
  axiosInstance.delete<MaintenanceRecord>(`/maintenance-records/${id}/receipt`).then((r) => r.data);
