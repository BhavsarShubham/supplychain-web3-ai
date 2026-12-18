import React from "react";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { apiFetch } from "../lib/api";
import { StatusBadge } from "../components/StatusBadge";
import type { ProductDetail } from "../types";

interface VerifyResponse {
  is_authentic: boolean;
  onchain: {
    rpc_connected: boolean;
    is_authentic: boolean;
    status_history_count?: number;
    ownership_history_count?: number;
  };
}

export const ProductDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  const detailQuery = useQuery({
    queryKey: ["product-detail", id],
    queryFn: () => apiFetch<ProductDetail>(`/products/${id}/`),
    enabled: Boolean(id),
  });

  const verifyQuery = useQuery({
    queryKey: ["product-verify", id],
    queryFn: () => apiFetch<VerifyResponse>(`/products/${id}/verify/`),
    enabled: Boolean(id),
  });

  if (detailQuery.isLoading) {
    return <p className="text-sm text-slate-400">Loading product timeline...</p>;
  }

  const product = detailQuery.data;
  if (!product) {
    return <p className="text-sm text-rose-400">Product not found.</p>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900 p-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold">{product.name}</h1>
            <StatusBadge status={product.status} />
          </div>
          <p className="mt-1 font-mono text-xs text-slate-400">
            On-Chain ID #{product.onchain_id} • SKU: {product.sku} • Batch: {product.batch_number}
          </p>
          <p className="mt-2 text-xs text-slate-400">
            Manufacturer: <span className="font-mono text-slate-200">{product.manufacturer_address}</span>
          </p>
          <p className="text-xs text-slate-400">
            Current Owner: <span className="font-mono text-slate-200">{product.current_owner_address}</span>
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-right">
          <p className="text-xs uppercase text-slate-400">On-Chain Authenticity</p>
          {verifyQuery.data?.is_authentic ? (
            <p className="mt-1 text-sm font-bold text-emerald-400">✓ Verified Authentic</p>
          ) : (
            <p className="mt-1 text-sm font-bold text-amber-400">Checking / Unverified</p>
          )}
          {verifyQuery.data?.onchain?.rpc_connected && (
            <p className="mt-1 text-xs text-slate-500">
              {verifyQuery.data.onchain.status_history_count} status /{" "}
              {verifyQuery.data.onchain.ownership_history_count} custody records
            </p>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="mb-4 text-base font-semibold">Status Timeline</h2>
          <ol className="space-y-4 border-l border-slate-700 pl-4">
            {product.status_events.map((evt) => (
              <li key={evt.id} className="relative">
                <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-emerald-400" />
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-white">
                    {evt.old_status} → {evt.new_status}
                  </span>
                  {evt.is_anomalous && (
                    <span className="rounded bg-rose-500/20 px-2 py-0.5 text-xs font-semibold text-rose-300">
                      AI Anomaly ({evt.anomaly_score?.toFixed(2)})
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-300">{evt.location}</p>
                {evt.note && <p className="text-xs text-slate-400">{evt.note}</p>}
                <p className="mt-1 font-mono text-[11px] text-slate-500">
                  {new Date(evt.event_timestamp).toLocaleString()} • tx {evt.tx_hash.slice(0, 10)}...
                </p>
              </li>
            ))}
          </ol>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="mb-4 text-base font-semibold">Custody Transfer History</h2>
          <ol className="space-y-4 border-l border-slate-700 pl-4">
            {product.custody_transfers.map((tr) => (
              <li key={tr.id} className="relative">
                <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-sky-400" />
                <p className="font-mono text-xs text-slate-200">
                  {tr.from_address.slice(0, 8)}... → {tr.to_address.slice(0, 8)}...
                </p>
                <p className="text-xs text-slate-300">{tr.location}</p>
                {tr.note && <p className="text-xs text-slate-400">{tr.note}</p>}
                <p className="mt-1 font-mono text-[11px] text-slate-500">
                  {new Date(tr.event_timestamp).toLocaleString()} • tx {tr.tx_hash.slice(0, 10)}...
                </p>
              </li>
            ))}
            {product.custody_transfers.length === 0 && (
              <p className="text-xs text-slate-500">No custody transfers recorded yet.</p>
            )}
          </ol>
        </div>
      </div>
    </div>
  );
};

export default ProductDetailPage;
