import React, { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { getSupplyChainContract } from "../lib/web3";

export const CreateTransferPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [txMessage, setTxMessage] = useState<string | null>(null);
  const [txError, setTxError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Create Product state
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [batchNumber, setBatchNumber] = useState("");
  const [originLocation, setOriginLocation] = useState("");
  const [metadataUri, setMetadataUri] = useState("");

  // Transfer Custody state
  const [transferPid, setTransferPid] = useState("");
  const [recipient, setRecipient] = useState("");
  const [transferLocation, setTransferLocation] = useState("");
  const [transferNote, setTransferNote] = useState("");

  // Update Status state
  const [statusPid, setStatusPid] = useState("");
  const [newStatus, setNewStatus] = useState("1"); // 1=Shipped, 2=InTransit, 3=Delivered
  const [statusLocation, setStatusLocation] = useState("");
  const [statusNote, setStatusNote] = useState("");

  const syncAfterTx = async (hash: string) => {
    await apiFetch("/indexer/sync/", { method: "POST" });
    queryClient.invalidateQueries({ queryKey: ["products"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-stats"] });
    setTxMessage(`Confirmed & indexed! Tx: ${hash}`);
  };

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    setTxError(null);
    setTxMessage(null);
    setBusy(true);
    try {
      const contract = await getSupplyChainContract();
      const tx = await contract.createProduct(sku, name, batchNumber, originLocation, metadataUri);
      await tx.wait();
      await syncAfterTx(tx.hash);
      setSku("");
      setName("");
      setBatchNumber("");
      setOriginLocation("");
      setMetadataUri("");
    } catch (err) {
      setTxError(err instanceof Error ? err.message : "Create product transaction failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleTransferCustody = async (e: React.FormEvent) => {
    e.preventDefault();
    setTxError(null);
    setTxMessage(null);
    setBusy(true);
    try {
      const contract = await getSupplyChainContract();
      const tx = await contract.transferCustody(BigInt(transferPid), recipient, transferLocation, transferNote);
      await tx.wait();
      await syncAfterTx(tx.hash);
      setTransferPid("");
      setRecipient("");
      setTransferLocation("");
      setTransferNote("");
    } catch (err) {
      setTxError(err instanceof Error ? err.message : "Transfer custody transaction failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateStatus = async (e: React.FormEvent) => {
    e.preventDefault();
    setTxError(null);
    setTxMessage(null);
    setBusy(true);
    try {
      const contract = await getSupplyChainContract();
      const tx = await contract.updateStatus(BigInt(statusPid), Number(newStatus), statusLocation, statusNote);
      await tx.wait();
      await syncAfterTx(tx.hash);
      setStatusPid("");
      setStatusLocation("");
      setStatusNote("");
    } catch (err) {
      setTxError(err instanceof Error ? err.message : "Update status transaction failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">On-Chain Supply Chain Operations</h1>
        <p className="text-sm text-slate-400">
          Transactions are signed by MetaMask and automatically indexed into PostgreSQL.
        </p>
      </div>

      {txMessage && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-300">
          {txMessage}
        </div>
      )}
      {txError && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
          {txError}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={handleCreateProduct} className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-emerald-400">1. Create Product (Manufacturer)</h2>
          <input required placeholder="SKU (e.g. SKU-101)" value={sku} onChange={(e) => setSku(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input required placeholder="Product Name" value={name} onChange={(e) => setName(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input required placeholder="Batch Number" value={batchNumber} onChange={(e) => setBatchNumber(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input required placeholder="Origin Location" value={originLocation} onChange={(e) => setOriginLocation(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input placeholder="Metadata URI (optional)" value={metadataUri} onChange={(e) => setMetadataUri(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <button disabled={busy} className="w-full rounded-lg bg-emerald-500 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50">
            {busy ? "Processing..." : "Register On-Chain"}
          </button>
        </form>

        <form onSubmit={handleUpdateStatus} className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-amber-400">2. Update Status (Current Owner)</h2>
          <input required type="number" min="1" placeholder="On-Chain Product ID" value={statusPid} onChange={(e) => setStatusPid(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <select value={newStatus} onChange={(e) => setNewStatus(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm">
            <option value="1">Shipped</option>
            <option value="2">In Transit</option>
            <option value="3">Delivered</option>
          </select>
          <input required placeholder="Current Location" value={statusLocation} onChange={(e) => setStatusLocation(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input placeholder="Status Note" value={statusNote} onChange={(e) => setStatusNote(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <button disabled={busy} className="w-full rounded-lg bg-amber-500 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50">
            {busy ? "Processing..." : "Update Status"}
          </button>
        </form>

        <form onSubmit={handleTransferCustody} className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-sky-400">3. Transfer Custody (Current Owner)</h2>
          <input required type="number" min="1" placeholder="On-Chain Product ID" value={transferPid} onChange={(e) => setTransferPid(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input required placeholder="Recipient Wallet (0x...)" value={recipient} onChange={(e) => setRecipient(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs" />
          <input required placeholder="Handoff Location" value={transferLocation} onChange={(e) => setTransferLocation(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <input placeholder="Handoff Note" value={transferNote} onChange={(e) => setTransferNote(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          <button disabled={busy} className="w-full rounded-lg bg-sky-500 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50">
            {busy ? "Processing..." : "Transfer Custody"}
          </button>
        </form>
      </div>
    </div>
  );
};

export default CreateTransferPage;
