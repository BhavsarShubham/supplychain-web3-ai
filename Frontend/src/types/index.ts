export type Role = "ADMIN" | "MANUFACTURER" | "DISTRIBUTOR" | "RETAILER" | "CUSTOMER";

export type ProductStatus = "MANUFACTURED" | "SHIPPED" | "IN_TRANSIT" | "DELIVERED";

export interface User {
  id: number;
  wallet_address: string;
  role: Role;
  display_name: string;
  organization: string;
  last_login: string | null;
  created_at: string;
}

export interface Product {
  id: number;
  onchain_id: number;
  sku: string;
  name: string;
  batch_number: string;
  manufacturer_address: string;
  current_owner_address: string;
  status: ProductStatus;
  origin_location: string;
  current_location: string;
  metadata_uri?: string;
  tx_hash: string;
  block_number?: number;
  onchain_created_at: string;
  onchain_updated_at: string;
}

export interface StatusEvent {
  id: number;
  old_status: ProductStatus;
  new_status: ProductStatus;
  updated_by_address: string;
  location: string;
  note: string;
  tx_hash: string;
  block_number: number;
  log_index: number;
  event_timestamp: string;
  is_anomalous: boolean;
  anomaly_score: number | null;
}

export interface CustodyTransfer {
  id: number;
  from_address: string;
  to_address: string;
  location: string;
  note: string;
  tx_hash: string;
  block_number: number;
  log_index: number;
  event_timestamp: string;
}

export interface ProductDetail extends Product {
  status_events: StatusEvent[];
  custody_transfers: CustodyTransfer[];
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface DashboardStats {
  total_products: number;
  total_transfers: number;
  total_status_events: number;
  anomalous_events: number;
  by_status: Record<ProductStatus, number>;
}

export interface DemandForecastResult {
  predicted_demand_units: number;
  confidence_band: { low: number; high: number };
  model_version: string;
}

export interface DelayPredictionResult {
  delay_probability: number;
  is_delay_likely: boolean;
  risk_level: "LOW" | "MEDIUM" | "HIGH";
  model_version: string;
}

export interface AnomalyDetectionResult {
  is_anomaly: boolean;
  anomaly_score: number;
  severity: "NORMAL" | "WARNING" | "CRITICAL";
  model_version: string;
}
