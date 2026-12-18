import React from "react";
import type { ProductStatus } from "../types";

const STYLES: Record<ProductStatus, string> = {
  MANUFACTURED: "bg-indigo-500/20 text-indigo-300 border-indigo-500/40",
  SHIPPED: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  IN_TRANSIT: "bg-sky-500/20 text-sky-300 border-sky-500/40",
  DELIVERED: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
};

export const StatusBadge: React.FC<{ status: ProductStatus }> = ({ status }) => (
  <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${STYLES[status]}`}>
    {status.replace("_", " ")}
  </span>
);
