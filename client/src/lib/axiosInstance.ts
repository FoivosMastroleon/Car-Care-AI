import axios from "axios";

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

const axiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
});

axiosInstance.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

axiosInstance.interceptors.response.use(
  (response) => response,
  (error) => {
    // A 401 from login/register just means wrong credentials; anywhere else it means the session is over.
    const isLoginRequest = ["/auth/login", "/auth/register"].includes(error.config?.url ?? "");
    if (error.response?.status === 401 && !isLoginRequest) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
    return Promise.reject(new Error(getErrorMessage(error)));
  }
);

export default axiosInstance;
