import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { login, logout, register } from "@/api/auth";
import { refreshSession, setAccessToken, setSessionListener } from "@/lib/axiosInstance";
import type { LoginFields, RegisterFields } from "@/schemas/auth";
import type { User } from "@/types";

type AuthContextProps = {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  loginUser: (fields: LoginFields) => Promise<void>;
  registerUser: (fields: RegisterFields) => Promise<void>;
  logoutUser: () => Promise<void>;
  updateUser: (user: User) => void;
};

const AuthContext = createContext<AuthContextProps | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // On page load the access token is gone (it lives only in memory), so try the refresh cookie.
  // The refresh response also carries a fresh copy of the user, so a changed role shows up here.
  useEffect(() => {
    setSessionListener({ onRefreshed: setUser, onExpired: () => setUser(null) });

    // Older versions kept the token in localStorage; it no longer works and should not linger.
    localStorage.removeItem("token");
    localStorage.removeItem("user");

    refreshSession()
      .catch(() => setUser(null))
      .finally(() => setIsLoading(false));

    return () => setSessionListener(null);
  }, []);

  const startSession = (newUser: User, newToken: string) => {
    setAccessToken(newToken);
    setUser(newUser);
  };

  const loginUser = async (fields: LoginFields) => {
    const res = await login(fields);
    startSession(res.user, res.accessToken);
  };

  const registerUser = async (fields: RegisterFields) => {
    const res = await register(fields);
    startSession(res.user, res.accessToken);
  };

  const logoutUser = async () => {
    try {
      await logout();
    } catch {
      // Even if the server is unreachable, the user must end up logged out here.
    }
    setAccessToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        loginUser,
        registerUser,
        logoutUser,
        updateUser: setUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
};
