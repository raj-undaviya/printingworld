"use client";
import { useEffect, useState } from "react";
import { Select } from "@/components/forms";
import { LoadingState, ErrorState } from "@/components/feedback";
import { renew } from "@/lib/auth/actions";
import { readDashboard } from "./request";
import type { DashboardData, DataMode, Query } from "./contracts";
import { Overview, Analytics } from "./overview";
import { Operations } from "./operations";
import "./styles.css";

type Props = {
  branch: string;
  userId: string;
  start: string;
  end: string;
  onDemo: (demo: boolean) => void;
};
export function Dashboard({ branch, userId, start, end, onDemo }: Props) {
  const storage = "pw-dashboard-" + JSON.stringify([userId, branch]);
  const [mode, setMode] = useState<DataMode>("live");
  const [allowed, allow] = useState(false);
  const [vertical, filterVertical] = useState("All");
  const [channel, filterChannel] = useState("All");
  const [compare, setCompare] = useState(true);
  const [attempt, retry] = useState(0);
  const query = JSON.stringify({
    mode,
    branch,
    start,
    end,
    vertical,
    channel,
    compare,
  } satisfies Query);
  const [result, show] = useState<{
    key: string;
    data?: DashboardData;
    error?: number;
  }>();
  const key = query + attempt;
  const current = result?.key === key ? result : null;
  const data = current?.data;
  useEffect(() => {
    let active = true;
    async function load() {
      const params: Query = JSON.parse(query);
      let r = await readDashboard(params);
      if (!active) return;
      if ("error" in r && r.error === 401) {
        const state = await renew();
        if (!active) return;
        if (state === "expired") {
          location.replace("/login");
          return;
        }
        if (state === "ok") r = await readDashboard(params);
      }
      if (!active) return;
      if ("data" in r) {
        allow(r.data.demoAllowed);
        if (
          mode === "live" &&
          r.data.demoAllowed &&
          sessionStorage.getItem(storage) === "demo"
        ) {
          setMode("demo");
          onDemo(true);
          return;
        }
      }
      show({ key, ...r });
    }
    load().catch(() => {
      if (active) show({ key, error: 503 });
    });
    return () => {
      active = false;
    };
  }, [key, mode, query, storage, onDemo]);
  function select(next: DataMode) {
    sessionStorage.setItem(storage, next);
    setMode(next);
    if (next !== mode) onDemo(next === "demo");
  }
  return (
    <div className="pw-dashboard" data-mode={mode}>
      <div className="dash-controls">
        <div
          aria-label="Dashboard data"
          role="group"
          className="inline-flex rounded-control bg-muted border p-1"
        >
          {(["live", "demo"] as const).map((x) =>
            x === "demo" && !allowed ? null : (
              <button
                key={x}
                className="px-3 min-h-9 text-label-lg rounded-control aria-pressed:bg-card aria-pressed:text-accent-foreground aria-pressed:shadow-sm"
                aria-pressed={x === mode}
                onClick={() => select(x)}
              >
                {x === "demo" ? "Demo Data" : "Live Data"}
              </button>
            ),
          )}
        </div>
        <Select
          aria-label="Business vertical"
          value={vertical}
          onChange={(e) => filterVertical(e.target.value)}
          options={[
            { value: "All", label: "All verticals" },
            { value: "Printing", label: "3D printing" },
            { value: "Filament", label: "Filament" },
          ]}
        />
        <Select
          aria-label="Sales channel"
          value={channel}
          onChange={(e) => filterChannel(e.target.value)}
          options={[
            "All",
            "Ecommerce",
            "Retail",
            "Wholesale & B2B",
            "Custom orders",
          ].map((value) => ({
            value,
            label: value === "All" ? "All channels" : value,
          }))}
        />
        <label className="inline-flex items-center gap-2 text-label-lg">
          <input
            type="checkbox"
            checked={compare}
            onChange={(e) => setCompare(e.target.checked)}
          />
          Compare previous period
        </label>
        {mode === "demo" && (
          <div className="demo-flag" role="status">
            Demo Data · Fictional records
          </div>
        )}
      </div>
      {!current ? (
        <LoadingState label="Loading dashboard" />
      ) : current.error === 403 ? (
        <p role="alert">Dashboard access denied for this scope.</p>
      ) : !data ? (
        <ErrorState
          message={
            current.error === 400
              ? "Choose dates within the reporting window."
              : "Dashboard source unavailable."
          }
          retry={() => retry(attempt + 1)}
        />
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <p className="mr-auto">
              {data.prior && "vs " + data.prior.join(" – ") + " · "}Branch
              snapshot {data.asOf}
            </p>
            {data.operations?.alerts.map((x) => (
              <span
                className="rounded-control px-2 py-1 text-label-md bg-warning-bg text-warning"
                key={x}
              >
                {x}
              </span>
            ))}
          </div>
          <Overview data={data} />
          <Analytics data={data} />
          <Operations data={data} />
        </>
      )}
    </div>
  );
}
