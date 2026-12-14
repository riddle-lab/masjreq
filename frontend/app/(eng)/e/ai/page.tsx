"use client";

import { useCallback, useEffect, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { API_PROXY_PREFIX } from "@/lib/api";

type ModelEntry = {
  id: string;
  name: string;
  kind: string;
  status: string;
  provider: string;
  simulated_training: boolean;
  description: string;
  metrics: Record<string, string>;
  card?: {
    purpose: string;
    training_data_summary: string;
    limitations: string[];
    version: string;
  } | null;
  drift?: { status: string; psi: string; notes: string; features_watched: string[] } | null;
  explainability?: {
    method: string;
    narrative: string;
    top_features: Array<Record<string, string>>;
  } | null;
};

type PolicyDecision = {
  decision_id: string;
  policy: string;
  allowed: boolean;
  reason: string;
  checked_at: string;
  provider: string;
  pii_detected: string[];
};

type PredictResult = {
  model_id: string;
  prediction: Record<string, unknown>;
  explanation?: { narrative: string; top_features: Array<Record<string, string>> } | null;
  policy?: PolicyDecision | null;
};

type LlmResponse = {
  text: string;
  provider: string;
  deterministic: boolean;
  model_id: string;
  policy: PolicyDecision;
};

export default function PrivateAiPage() {
  const [models, setModels] = useState<ModelEntry[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [policies, setPolicies] = useState<PolicyDecision[]>([]);
  const [prompt, setPrompt] = useState(
    "Why did USD/AED desk PnL move −1.2M AED today?",
  );
  const [allowCloud, setAllowCloud] = useState(false);
  const [llm, setLlm] = useState<LlmResponse | null>(null);
  const [prediction, setPrediction] = useState<PredictResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [mRes, pRes] = await Promise.all([
        fetch(`${API_PROXY_PREFIX}/v1/ai/models`, { cache: "no-store" }),
        fetch(`${API_PROXY_PREFIX}/v1/ai/policy?limit=20`, { cache: "no-store" }),
      ]);
      if (!mRes.ok) throw new Error(`models HTTP ${mRes.status}`);
      const mData = (await mRes.json()) as ModelEntry[];
      setModels(mData);
      setSelectedId((prev) => prev ?? mData.find((m) => m.kind === "ml")?.id ?? mData[0]?.id ?? null);
      if (pRes.ok) setPolicies((await pRes.json()) as PolicyDecision[]);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load private AI");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const selected = models.find((m) => m.id === selectedId) ?? null;

  async function runLlm() {
    setBusy(true);
    try {
      const res = await fetch(`${API_PROXY_PREFIX}/v1/ai/llm`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ prompt, purpose: "assistant", allow_cloud: allowCloud }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setLlm((await res.json()) as LlmResponse);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "LLM call failed");
    } finally {
      setBusy(false);
    }
  }

  async function runPredict() {
    if (!selected || selected.kind !== "ml") return;
    setBusy(true);
    try {
      const features =
        selected.id === "ml-mtm-pnl-anomaly"
          ? { daily_pnl_aed: "-1200000", mtm_change_aed: "-850000", desk: "USD/AED" }
          : selected.id === "ml-funding-liquidity-forecast"
            ? { nostro_aed: "185000000", expected_out_aed: "197000000", hqla_buffer: "0.15" }
            : { counterparty_id: "CPTY-BANKX-001", external_notch_delta: -1, cds_proxy: 85 };
      const res = await fetch(`${API_PROXY_PREFIX}/v1/ai/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ model_id: selected.id, features }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setPrediction((await res.json()) as PredictResult);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Predict failed");
    } finally {
      setBusy(false);
    }
  }

  const llms = models.filter((m) => m.kind === "llm");
  const mls = models.filter((m) => m.kind === "ml");

  return (
    <div className="space-y-5">
      <PageHeader
        title="Private AI"
        description="In-bank model gateway (deterministic by default, optional Ollama), PII / residency policy with a visible decision log, and small ML models for MTM anomaly, funding forecast and rating-drift early warning."
      />

      {error ? (
        <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </p>
      ) : null}

      <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-2 text-[12.5px] text-emerald-950 dark:border-emerald-900 dark:bg-emerald-950/30 dark:text-emerald-100">
        Policy: <strong>no data leaves the bank</strong>. Cloud providers are blocked unless
        explicitly allowed — and never when PII is detected.
      </div>

      <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
        <aside className="space-y-4">
          <div>
            <SectionTitle>LLM registry</SectionTitle>
            <ModelList models={llms} selectedId={selectedId} onSelect={setSelectedId} />
          </div>
          <div>
            <SectionTitle>ML models</SectionTitle>
            <ModelList models={mls} selectedId={selectedId} onSelect={setSelectedId} />
          </div>
        </aside>

        <section className="space-y-4 rounded-xl bg-white p-4 ring-1 ring-foreground/10 dark:bg-zinc-950">
          {selected ? (
            <>
              <div>
                <h2 className="text-lg font-semibold">{selected.name}</h2>
                <p className="mt-1 text-[12.5px] text-muted-foreground">{selected.description}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge>{selected.kind}</Badge>
                  <Badge variant="secondary">{selected.provider}</Badge>
                  <Badge variant="outline">{selected.status}</Badge>
                  {selected.simulated_training ? (
                    <Badge variant="outline">SIMULATED training</Badge>
                  ) : null}
                </div>
              </div>

              {selected.card ? (
                <div>
                  <SectionTitle>Model card</SectionTitle>
                  <p className="text-[12.5px]">{selected.card.purpose}</p>
                  <p className="mt-1 text-[11px] text-muted-foreground">
                    {selected.card.training_data_summary}
                  </p>
                  <ul className="mt-2 list-disc pl-4 text-[11px] text-muted-foreground">
                    {selected.card.limitations.map((l) => (
                      <li key={l}>{l}</li>
                    ))}
                  </ul>
                  <div className="mt-2 flex flex-wrap gap-2 text-[11px]">
                    {Object.entries(selected.metrics).map(([k, v]) => (
                      <Badge key={k} variant="secondary">
                        {k}: {v}
                      </Badge>
                    ))}
                  </div>
                </div>
              ) : null}

              {selected.drift ? (
                <div>
                  <SectionTitle>Drift</SectionTitle>
                  <p className="text-[12.5px]">
                    {selected.drift.status} · PSI {selected.drift.psi} — {selected.drift.notes}
                  </p>
                </div>
              ) : null}

              {selected.explainability ? (
                <div>
                  <SectionTitle>Explainability</SectionTitle>
                  <p className="text-[12.5px]">{selected.explainability.narrative}</p>
                  <ul className="mt-1 text-[11px] text-muted-foreground">
                    {selected.explainability.top_features.map((f) => (
                      <li key={f.feature}>
                        {f.feature}: {f.weight}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {selected.kind === "ml" ? (
                <div>
                  <Button type="button" disabled={busy} onClick={() => void runPredict()}>
                    Run prediction
                  </Button>
                  {prediction && prediction.model_id === selected.id ? (
                    <div className="mt-3 rounded-md border border-zinc-100 p-3 text-[12px] dark:border-zinc-800">
                      <pre className="overflow-auto">{JSON.stringify(prediction.prediction, null, 2)}</pre>
                      {prediction.explanation ? (
                        <p className="mt-2 text-muted-foreground">{prediction.explanation.narrative}</p>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              ) : (
                <div>
                  <SectionTitle>Private LLM sandbox</SectionTitle>
                  <textarea
                    className="h-24 w-full rounded-md border border-zinc-200 bg-zinc-50 p-2 text-sm dark:border-zinc-700 dark:bg-zinc-900"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                  />
                  <div className="mt-2 flex flex-wrap items-center gap-3 text-[12px]">
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={allowCloud}
                        onChange={(e) => setAllowCloud(e.target.checked)}
                      />
                      Allow cloud (will still block on PII)
                    </label>
                    <Button type="button" disabled={busy} onClick={() => void runLlm()}>
                      Ask private LLM
                    </Button>
                  </div>
                  {llm ? (
                    <div className="mt-3 space-y-2 rounded-md border border-zinc-100 p-3 text-[12.5px] dark:border-zinc-800">
                      <p>{llm.text}</p>
                      <p className="text-[11px] text-muted-foreground">
                        provider={llm.provider} · model={llm.model_id}
                        {llm.deterministic ? " · deterministic" : ""}
                      </p>
                      <p className="text-[11px]">
                        Policy: {llm.policy.allowed ? "allowed" : "blocked"} — {llm.policy.reason}
                      </p>
                    </div>
                  ) : null}
                </div>
              )}
            </>
          ) : (
            <p className="text-sm text-muted-foreground">Select a model.</p>
          )}

          <div className="border-t border-zinc-100 pt-4 dark:border-zinc-800">
            <SectionTitle>Policy decision log</SectionTitle>
            {policies.length === 0 ? (
              <p className="text-[12px] text-muted-foreground">
                No decisions yet — run an LLM or prediction call.
              </p>
            ) : (
              <ul className="max-h-48 space-y-1.5 overflow-auto text-[11px]">
                {policies.map((d) => (
                  <li
                    key={d.decision_id}
                    className="rounded border border-zinc-100 px-2 py-1.5 dark:border-zinc-800"
                  >
                    <span className={d.allowed ? "text-emerald-700" : "text-red-700"}>
                      {d.allowed ? "ALLOW" : "BLOCK"}
                    </span>{" "}
                    · {d.provider} · {d.reason}
                    {d.pii_detected.length ? ` · PII: ${d.pii_detected.join(", ")}` : ""}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

function ModelList({
  models,
  selectedId,
  onSelect,
}: {
  models: ModelEntry[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <ul className="space-y-1.5">
      {models.map((m) => (
        <li key={m.id}>
          <button
            type="button"
            onClick={() => onSelect(m.id)}
            className={`w-full rounded-lg px-3 py-2 text-left text-sm transition ${
              selectedId === m.id
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                : "bg-zinc-50 hover:bg-zinc-100 dark:bg-zinc-900 dark:hover:bg-zinc-800"
            }`}
          >
            <div className="font-medium">{m.name}</div>
            <div className="mt-0.5 text-[11px] opacity-70">
              {m.kind} · {m.provider}
            </div>
          </button>
        </li>
      ))}
    </ul>
  );
}
