import axiosInstance from "@/lib/axiosInstance";
import type { LoginFields, RegisterFields } from "@/schemas/auth";
import type { User } from "@/types";

type AuthResponse = {
  accessToken: string;
  tokenType: string;
  user: User;
};

export const register = (data: RegisterFields) =>
  axiosInstance.post<AuthResponse>("/auth/register", data).then((r) => r.data);


export const login = (data: LoginFields) =>
  axiosInstance.post<AuthResponse>("/auth/login", data).then((r) => r.data);

export const getMe = () => axiosInstance.get<User>("/auth/me").then((r) => r.data);

export const updateProfile = (username: string) =>
  axiosInstance.patch<User>("/auth/me", { username }).then((r) => r.data);

export const changePassword = (currentPassword: string, newPassword: string) =>
  axiosInstance.put("/auth/me/password", { currentPassword, newPassword });
