import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { getMe, login, register } from "@/api/auth";
import type { LoginFields, RegisterFields } from "@/schemas/auth";
import type { User } from "@/types";

type AuthContextProps = {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  loginUser: (fields: LoginFields) => Promise<void>;
  registerUser: (fields: RegisterFields) => Promise<void>;
  logoutUser: () => void;
  updateUser: (user: User) => void;
};

const AuthContext = createContext<AuthContextProps | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("token"));
  const [user, setUser] = useState<User | null>(() => {
    const stored = localStorage.getItem("user");
    return stored ? (JSON.parse(stored) as User) : null;
  });

  const saveAuth = (newUser: User, newToken: string) => {
    localStorage.setItem("token", newToken);
    localStorage.setItem("user", JSON.stringify(newUser));
    setToken(newToken);
    setUser(newUser);
  };

  const updateUser = (updatedUser: User) => {
    localStorage.setItem("user", JSON.stringify(updatedUser));
    setUser(updatedUser);
  };

  // The stored user can be stale (e.g. an admin changed the role), so refresh it from the server.
  useEffect(() => {
    if (!token) return;
    getMe()
      .then(updateUser)
      .catch(() => {});
  }, [token]);

  const loginUser = async (fields: LoginFields) => {
    const res = await login(fields);
    saveAuth(res.user, res.accessToken);
  };

  const registerUser = async (fields: RegisterFields) => {
    const res = await register(fields);
    saveAuth(res.user, res.accessToken);
  };

  const logoutUser = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token,
        loginUser,
        registerUser,
        logoutUser,
        updateUser,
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
