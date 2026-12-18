import React, { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import type { AnomalyDetectionResult, DelayPredictionResult, DemandForecastResult } from "../types";

export const AIInsightsPage: React.FC = () => {
  // Demand Forecast inputs
  const [month, setMonth] = useState(11);
  const [dayOfWeek, setDayOfWeek] = useState(2);
  const [avgDemand, setAvgDemand] = useState(320);
  const [unitPrice, setUnitPrice] = useState(65);
  const [promo, setPromo] = useState(true);

  // Delay Prediction inputs
  const [distanceKm, setDistanceKm] = useState(1400);
  const [custodyHops, setCustodyHops] = useState(3);
  const [carrierLoad, setCarrierLoad] = useState(78);
  const [weather, setWeather] = useState(1);
  const [customs, setCustoms] = useState(false);

  // Anomaly Detection inputs
  const [hoursSince, setHoursSince] = useState(0.1);
  const [stepDelta, setStepDelta] = useState(3);
  const [anomHops, setAnomHops] = useState(8);
  const [hourOfDay, setHourOfDay] = useState(2);

  const demandMutation = useMutation({
    mutationFn: () =>
      apiFetch<DemandForecastResult>("/ai/demand-forecast/", {
        method: "POST",
        body: JSON.stringify({
          month,
          day_of_week: dayOfWeek,
          avg_recent_demand: avgDemand,
          unit_price: unitPrice,
          promotion_active: promo,
        }),
      }),
  });

  const delayMutation = useMutation({
    mutationFn: () =>
      apiFetch<DelayPredictionResult>("/ai/delay-prediction/", {
        method: "POST",
        body: JSON.stringify({
          distance_km: distanceKm,
          custody_hops: custodyHops,
          carrier_load_pct: carrierLoad,
          weather_severity: weather,
          customs_clearance: customs,
        }),
      }),
  });

  const anomalyMutation = useMutation({
    mutationFn: () =>
      apiFetch<AnomalyDetectionResult>("/ai/anomaly-detection/", {
        method: "POST",
        body: JSON.stringify({
          hours_since_last_update: hoursSince,
          status_step_delta: stepDelta,
          custody_hops: anomHops,
          hour_of_day: hourOfDay,
        }),
      }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Supply Chain Insights</h1>
        <p className="text-sm text-slate-400">
          Powered by scikit-learn models via Django AI-Bridge
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Demand Forecast */}
        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-emerald-400">Demand Forecasting</h2>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Month (1-12)</span>
              <input type="number" min={1} max={12} value={month} onChange={(e) => setMonth(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Day (0-6)</span>
              <input type="number" min={0} max={6} value={dayOfWeek} onChange={(e) => setDayOfWeek(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Avg Recent Demand</span>
              <input type="number" value={avgDemand} onChange={(e) => setAvgDemand(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Unit Price ($)</span>
              <input type="number" value={unitPrice} onChange={(e) => setUnitPrice(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={promo} onChange={(e) => setPromo(e.target.checked)} />
            Promotion Active
          </label>
          <button
            onClick={() => demandMutation.mutate()}
            disabled={demandMutation.isPending}
            className="w-full rounded-lg bg-emerald-500 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
          >
            Run Demand Forecast
          </button>
          {demandMutation.data && (
            <div className="rounded-lg bg-slate-950 p-3 text-xs">
              <p className="font-bold text-emerald-400">
                Predicted: {demandMutation.data.predicted_demand_units} units
              </p>
              <p className="text-slate-400">
                Band: {demandMutation.data.confidence_band.low} – {demandMutation.data.confidence_band.high}
              </p>
            </div>
          )}
        </div>

        {/* Delay Prediction */}
        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-amber-400">Delivery Delay Prediction</h2>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Distance (km)</span>
              <input type="number" value={distanceKm} onChange={(e) => setDistanceKm(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Custody Hops</span>
              <input type="number" value={custodyHops} onChange={(e) => setCustodyHops(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Carrier Load (%)</span>
              <input type="number" value={carrierLoad} onChange={(e) => setCarrierLoad(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Weather (0-3)</span>
              <input type="number" min={0} max={3} value={weather} onChange={(e) => setWeather(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={customs} onChange={(e) => setCustoms(e.target.checked)} />
            Customs Clearance Required
          </label>
          <button
            onClick={() => delayMutation.mutate()}
            disabled={delayMutation.isPending}
            className="w-full rounded-lg bg-amber-500 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400"
          >
            Predict Delay Risk
          </button>
          {delayMutation.data && (
            <div className="rounded-lg bg-slate-950 p-3 text-xs">
              <p className="font-bold text-amber-400">
                Risk: {delayMutation.data.risk_level} ({(delayMutation.data.delay_probability * 100).toFixed(1)}%)
              </p>
              <p className="text-slate-400">
                Delay Likely: {delayMutation.data.is_delay_likely ? "Yes" : "No"}
              </p>
            </div>
          )}
        </div>

        {/* Anomaly Detection */}
        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-rose-400">Anomaly / Fraud Detection</h2>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Hours Since Update</span>
              <input type="number" step="0.1" value={hoursSince} onChange={(e) => setHoursSince(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Status Step Delta</span>
              <input type="number" value={stepDelta} onChange={(e) => setStepDelta(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Custody Hops</span>
              <input type="number" value={anomHops} onChange={(e) => setAnomHops(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Hour of Day (0-23)</span>
              <input type="number" min={0} max={23} value={hourOfDay} onChange={(e) => setHourOfDay(Number(e.target.value))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            </label>
          </div>
          <button
            onClick={() => anomalyMutation.mutate()}
            disabled={anomalyMutation.isPending}
            className="w-full rounded-lg bg-rose-500 py-2 text-sm font-semibold text-slate-950 hover:bg-rose-400"
          >
            Check Update Anomaly
          </button>
          {anomalyMutation.data && (
            <div className="rounded-lg bg-slate-950 p-3 text-xs">
              <p className={`font-bold ${anomalyMutation.data.is_anomaly ? "text-rose-400" : "text-emerald-400"}`}>
                {anomalyMutation.data.is_anomaly ? "⚠ Anomaly Detected" : "✓ Normal Pattern"} ({anomalyMutation.data.severity})
              </p>
              <p className="text-slate-400">Score: {anomalyMutation.data.anomaly_score}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AIInsightsPage;
