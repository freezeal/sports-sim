import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, getStoredToken, setStoredToken } from "../lib/api";
import type { UserRead, WalletRead } from "../types/api";

interface AuthContextValue {
  user: UserRead | null;
  wallet: WalletRead | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (email: string, username: string, password: string) => Promise<void>;
  logout: () => void;
  refreshWallet: () => Promise<void>;
  claimRelief: () => Promise<number>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserRead | null>(null);
  const [wallet, setWallet] = useState<WalletRead | null>(null);
  const [loading, setLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setWallet(null);
      setLoading(false);
      return;
    }
    try {
      const [me, w] = await Promise.all([api.me(), api.wallet()]);
      setUser(me);
      setWallet(w);
    } catch {
      setStoredToken(null);
      setUser(null);
      setWallet(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const login = useCallback(
    async (username: string, password: string) => {
      const tok = await api.login(username, password);
      setStoredToken(tok.access_token);
      await loadSession();
    },
    [loadSession],
  );

  const register = useCallback(
    async (email: string, username: string, password: string) => {
      await api.register(email, username, password);
      await login(username, password);
    },
    [login],
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setWallet(null);
  }, []);

  const refreshWallet = useCallback(async () => {
    if (!getStoredToken()) return;
    const w = await api.wallet();
    setWallet(w);
  }, []);

  const claimRelief = useCallback(async () => {
    const res = await api.claimRelief();
    setWallet((prev) => ({
      balance: res.balance,
      updated_at: prev?.updated_at ?? new Date().toISOString(),
    }));
    return res.balance;
  }, []);

  return (
    <AuthContext.Provider value={{ user, wallet, loading, login, register, logout, refreshWallet, claimRelief }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
