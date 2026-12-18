import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, ensureCsrfCookie, refreshAccessToken, setAccessToken } from "../lib/api";
import { buildSiweMessage, getProviderAndSigner } from "../lib/web3";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  loginWithMetaMask: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const bootstrap = async () => {
      try {
        await ensureCsrfCookie();
        const token = await refreshAccessToken();
        if (token) {
          const me = await apiFetch<User>("/auth/me/");
          setUser(me);
        }
      } catch {
        setUser(null);
      } finally {
        setLoading(false);
      }
    };
    bootstrap();
  }, []);

  const loginWithMetaMask = useCallback(async () => {
    await ensureCsrfCookie();
    const { signer } = await getProviderAndSigner();
    const address = await signer.getAddress();

    const nonceRes = await apiFetch<{
      nonce: string;
      domain: string;
      chain_id: number;
    }>("/auth/nonce/", {
      method: "POST",
      body: JSON.stringify({ wallet_address: address }),
    });

    const message = buildSiweMessage({
      domain: nonceRes.domain,
      address,
      uri: window.location.origin,
      chainId: nonceRes.chain_id,
      nonce: nonceRes.nonce,
    });

    const signature = await signer.signMessage(message);

    const verifyRes = await apiFetch<{ access: string; user: User }>("/auth/verify/", {
      method: "POST",
      body: JSON.stringify({ message, signature }),
    });

    setAccessToken(verifyRes.access);
    setUser(verifyRes.user);
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiFetch("/auth/logout/", { method: "POST" });
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, loginWithMetaMask, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
