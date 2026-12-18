import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiFetch } from "../lib/api";
import { StatusBadge } from "../components/StatusBadge";
import type { DashboardStats, PaginatedResponse, Product } from "../types";

export const DashboardPage: React.FC = () => {
  const queryClient = useQueryClient();

  const statsQuery = useQuery({
    queryKey: ["dashboard-stats"],
    queryFn: () => apiFetch<DashboardStats>("/products/stats/"),
  });

  const recentQuery = useQuery({
    queryKey: ["products", { page: 1 }],
    queryFn: () => apiFetch<PaginatedResponse<Product>>("/products/?page=1"),
  });

  const syncMutation = useMutation({
    mutationFn: () => apiFetch<{ synced: boolean; events: number }>("/indexer/sync/", { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard-stats"] });
      queryClient.invalidateQueries({ queryKey: ["products"] });
    },
  });

  const stats = statsQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Supply Chain Dashboard</h1>
          <p className="text-sm text-slate-400">Real-time indexed on-chain provenance and AI alerts</p>
        </div>
        <button
          onClick={() => syncMutation.mutate()}
          disabled={syncMutation.isPending}
          className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
        >
          {syncMutation.isPending ? "Syncing Chain..." : "Sync On-Chain Events"}
        </button>
      </div>

      {syncMutation.data && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-300">
          Sync complete: {syncMutation.data.events} new event(s) indexed.
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Total Products", value: stats?.total_products ?? "—" },
          { label: "Custody Transfers", value: stats?.total_transfers ?? "—" },
          { label: "Status Events", value: stats?.total_status_events ?? "—" },
          {
            label: "AI Anomaly Alerts",
            value: stats?.anomalous_events ?? "—",
            highlight: (stats?.anomalous_events ?? 0) > 0,
          },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{card.label}</p>
            <p className={`mt-2 text-3xl font-bold ${card.highlight ? "text-rose-400" : "text-white"}`}>
              {card.value}
            </p>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold">Recent Tracked Products</h2>
          <Link to="/products" className="text-xs font-medium text-emerald-400 hover:underline">
            View all →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-4">ID</th>
                <th className="py-2 pr-4">SKU</th>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Location</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {recentQuery.data?.results.slice(0, 5).map((p) => (
                <tr key={p.onchain_id} className="hover:bg-slate-800/40">
                  <td className="py-3 pr-4 font-mono text-xs text-slate-400">#{p.onchain_id}</td>
                  <td className="py-3 pr-4 font-medium">
                    <Link to={`/products/${p.onchain_id}`} className="text-emerald-400 hover:underline">
                      {p.sku}
                    </Link>
                  </td>
                  <td className="py-3 pr-4">{p.name}</td>
                  <td className="py-3 pr-4">
                    <StatusBadge status={p.status} />
                  </td>
                  <td className="py-3 pr-4 text-slate-400">{p.current_location || "—"}</td>
                </tr>
              ))}
              {recentQuery.data?.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-500">
                    No products indexed yet. Create one in Create / Transfer.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
