import axiosInstance from "@/lib/axiosInstance";
import type { CreateVehicleFields } from "@/schemas/vehicle";
import type { Vehicle } from "@/types";

export const getMyVehicles = () => axiosInstance.get<Vehicle[]>("/vehicles").then((r) => r.data);

export const getVehicleById = (id: string) =>
  axiosInstance.get<Vehicle>(`/vehicles/${id}`).then((r) => r.data);

export const createVehicle = (data: CreateVehicleFields) =>
  axiosInstance.post<Vehicle>("/vehicles", data).then((r) => r.data);

export const updateVehicle = (id: string, data: Partial<CreateVehicleFields>) =>
  axiosInstance.patch<Vehicle>(`/vehicles/${id}`, data).then((r) => r.data);

export const deleteVehicle = (id: string) => axiosInstance.delete(`/vehicles/${id}`);

export const uploadVehiclePhoto = (id: string, file: File) => {
  const formData = new FormData();
  formData.append("file", file);
  return axiosInstance.put<Vehicle>(`/vehicles/${id}/photo`, formData).then((r) => r.data);
};

export const deleteVehiclePhoto = (id: string) =>
  axiosInstance.delete<Vehicle>(`/vehicles/${id}/photo`).then((r) => r.data);
