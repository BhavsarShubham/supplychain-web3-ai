import React, { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export const LoginPage: React.FC = () => {
  const { user, loginWithMetaMask } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);

  if (user) {
    return <Navigate to="/" replace />;
  }

  const handleConnect = async () => {
    setError(null);
    setConnecting(true);
    try {
      await loginWithMetaMask();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to sign in with MetaMask.");
    } finally {
      setConnecting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-xl">
        <div className="mb-6 text-center">
          <h1 className="text-2xl font-bold text-emerald-400">SupplyTrack</h1>
          <p className="mt-2 text-sm text-slate-400">
            Web3 Provenance & AI-Assisted Supply Chain Platform
          </p>
        </div>

        <div className="mb-6 rounded-xl border border-slate-800 bg-slate-950/60 p-4 text-xs text-slate-300">
          <p className="font-semibold text-slate-200">Passwordless EIP-4361 Wallet Auth</p>
          <p className="mt-1 text-slate-400">
            Connect MetaMask on local Anvil (Chain ID 31337) and sign a one-time nonce to authenticate.
          </p>
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
            {error}
          </div>
        )}

        <button
          onClick={handleConnect}
          disabled={connecting}
          className="w-full rounded-xl bg-emerald-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
        >
          {connecting ? "Waiting for MetaMask Signature..." : "Connect MetaMask"}
        </button>
      </div>
    </div>
  );
};

export default LoginPage;
