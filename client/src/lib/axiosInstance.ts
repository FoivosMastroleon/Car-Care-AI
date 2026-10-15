import axios from "axios";
import type { InternalAxiosRequestConfig } from "axios";
import type { AuthResponse, User } from "@/types";

type ValidationIssue = { loc: (string | number)[]; msg: string };

const getErrorMessage = (error: unknown): string => {
  if (!axios.isAxiosError(error)) return "Something went wrong";

  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return (detail as ValidationIssue[]).map((issue) => `${issue.loc.at(-1)}: ${issue.msg}`).join(", ");
  }
  return error.message;
};

// The access token lives only in memory, so a script injected into the page cannot read it from storage.
// After a reload it is fetched again with the httpOnly refresh cookie.
let accessToken: string | null = null;

export const setAccessToken = (token: string | null) => {
  accessToken = token;
};

type SessionListener = {
  onRefreshed: (user: User) => void;
  onExpired: () => void;
};

let sessionListener: SessionListener | null = null;

export const setSessionListener = (listener: SessionListener | null) => {
  sessionListener = listener;
};

const baseConfig = {
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true,
  headers: { "X-Requested-With": "XMLHttpRequest" },
};

// No interceptors here, so a failing refresh can never trigger another refresh.
const refreshClient = axios.create(baseConfig);

const requestRefresh = () => refreshClient.post<AuthResponse>("/auth/refresh").then((r) => r.data);

let refreshPromise: Promise<AuthResponse> | null = null;

// Every caller that needs a refresh at the same moment shares one request, because the server
// accepts each refresh token only once. The Web Lock does the same across browser tabs: the
// second tab waits, then refreshes with the new cookie the first tab received.
export const refreshSession = (): Promise<AuthResponse> => {
  refreshPromise ??= (navigator.locks ? navigator.locks.request("carcare-auth-refresh", requestRefresh) : requestRefresh())
    .then((data) => {
      setAccessToken(data.accessToken);
      sessionListener?.onRefreshed(data.user);
      return data;
    })
    .finally(() => {
      refreshPromise = null;
    });
  return refreshPromise;
};

const axiosInstance = axios.create(baseConfig);

axiosInstance.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

const AUTH_URLS = ["/auth/login", "/auth/register", "/auth/refresh", "/auth/logout"];

axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retried?: boolean }) | undefined;
    // A 401 from login/register just means wrong credentials; anywhere else the access token has expired.
    const isAuthRequest = AUTH_URLS.includes(original?.url ?? "");

    if (error.response?.status === 401 && original && !isAuthRequest && !original._retried) {
      original._retried = true;
      try {
        await refreshSession();
        return axiosInstance(original);
      } catch {
        setAccessToken(null);
        sessionListener?.onExpired();
        return Promise.reject(new Error("Your session has expired, please log in again"));
      }
    }
    return Promise.reject(new Error(getErrorMessage(error)));
  }
);

export default axiosInstance;
