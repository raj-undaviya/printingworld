import { CircleHelp } from "lucide-react";
import { Card, ProgressBar } from "@/components/layout";
import { Tooltip } from "@/components/ui";
import {
  money,
  type DashboardData,
  type Metric,
  type Sales,
} from "./contracts";

const kpis = [
  [
    "revenue",
    "Total revenue",
    "Recognized invoice sales, excluding unpaid drafts.",
  ],
  [
    "expenses",
    "Total expenses",
    "Matched cost of goods plus operating expenses. Branch totals only.",
  ],
  ["gross", "Gross profit", "Recognized sales less matched product costs."],
  [
    "net",
    "Net profit",
    "Gross profit less operating expenses. Branch totals only.",
  ],
  ["orders", "Total orders", "Submitted orders, including cancellations."],
  [
    "ar",
    "Outstanding receivables",
    "Invoice balances after payments at period end.",
  ],
  ["active", "Active production jobs", "Running jobs at the branch snapshot."],
  [
    "utilization",
    "Printer utilization",
    "Printing time divided by scheduled time. Requires full period coverage.",
  ],
];
export function value(m: Metric) {
  return m.value === null
    ? "—"
    : m.unit === "INR"
      ? money(m.value)
      : m.value.toLocaleString("en-IN") + (m.unit === "%" ? "%" : "");
}
function change(m: Metric) {
  const current = m.value,
    prior = m.comparison;
  if (current === null) return "Unavailable";
  if (prior === null)
    return m.scope === "Current fleet" ? "Current snapshot" : null;
  if (prior === 0 || prior * current < 0)
    return "Prior " + value({ ...m, value: prior });
  const delta = current - prior;
  const rate =
    m.unit === "%"
      ? Math.abs(delta).toFixed(1) + " pp"
      : ((100 * Math.abs(delta)) / Math.abs(prior)).toFixed(1) + "%";
  return delta === 0 ? "Unchanged" : (delta > 0 ? "↑ Up " : "↓ Down ") + rate;
}
export function Overview({ data }: { data: DashboardData }) {
  const t = data.target;
  return (
    <>
      <section
        aria-label="Executive overview"
        className="grid grid-cols-2 gap-3 lg:grid-cols-4"
      >
        {kpis.map(([key, label, help]) => {
          const m = data.metrics[key];
          return (
            <Card key={key} className="flex flex-col gap-1">
              <div className="flex justify-between gap-1 items-start text-label-lg text-muted-foreground">
                {label}
                <Tooltip content={help}>
                  <button type="button" aria-label={"About " + label}>
                    <CircleHelp size={15} />
                  </button>
                </Tooltip>
              </div>
              <strong className="mt-auto text-[clamp(16px,1.6vw,24px)] tracking-tight tabular-nums">
                {value(m)}
              </strong>
              <span className="text-label-md text-muted-foreground">
                {change(m)}
              </span>
            </Card>
          );
        })}
      </section>
      {t && (
        <Card>
          <div className="flex flex-wrap justify-between gap-2">
            <div>
              <h2>Annual revenue target · {money(t.goal)}</h2>
              <p>
                1 Dec 2026 – 30 Nov 2027 · Organization-wide · Both verticals
              </p>
            </div>
            <span className="text-label-lg text-accent-foreground">
              {t.days} days left
            </span>
          </div>
          <dl className="grid gap-3 grid-cols-2 md:grid-cols-4 mt-4">
            {[
              ["Recognized", money(t.actual)],
              ["Remaining", money(t.remaining)],
              [
                "Achievement",
                t.achievement === null ? "—" : t.achievement + "%",
              ],
              ["Required per month", money(t.pace)],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v === "—" ? "— Unavailable" : v}</dd>
              </div>
            ))}
          </dl>
          {t.achievement !== null && (
            <div className="mt-4">
              <ProgressBar label="Target achievement" value={t.achievement} />
            </div>
          )}
        </Card>
      )}
    </>
  );
}

function Split({
  title,
  values,
}: {
  title: string;
  values: Record<string, number>;
}) {
  const total = Object.values(values).reduce((a, b) => a + b, 0);
  return (
    <div>
      <h3>{title}</h3>
      {Object.entries(values).map(([k, v]) => (
        <div key={k} className="mt-2">
          <div className="flex justify-between gap-2 text-label-lg">
            <span>{k}</span>
            <span>
              {money(v)}{" "}
              {total > 0 && " · " + Math.round((v * 100) / total) + "%"}
            </span>
          </div>
          <div className="h-1 mt-1 rounded-full bg-muted">
            <div
              className="h-1 rounded-full bg-accent-foreground"
              style={{ width: (total ? (v / total) * 100 : 0) + "%" }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function Trend({ sales, period }: { sales: Sales; period: string[] }) {
  const { series, previous } = sales;
  const max = Math.max(...series, ...(previous ?? []), 1);
  const points = (a: number[]) =>
    a.map((y, i) => [
      a.length === 1 ? 360 : 10 + (i * 700) / (a.length - 1),
      140 - (125 * y) / max,
    ]);
  return (
    <div className="min-w-0">
      <div className="flex flex-wrap justify-between gap-1">
        <h2>Revenue performance</h2>
        <p>━ Current {previous && " · ┄ Previous"}</p>
      </div>
      <svg
        role="img"
        aria-label="Daily recognized sales in INR. Values follow in daily figures."
        className="w-full my-1"
        viewBox="-48 0 768 154"
      >
        {[0, 0.5, 1].map((fraction) => (
          <text
            key={fraction}
            x="0"
            y={145 - 125 * fraction}
            fill="var(--muted-foreground)"
            fontSize={13}
            textAnchor="end"
          >
            {new Intl.NumberFormat("en-IN", {
              notation: "compact",
              maximumFractionDigits: 1,
            }).format(fraction * max)}
          </text>
        ))}
        {[15, 77.5, 140].map((y) => (
          <path
            key={y}
            d={"M10 " + y + "H710"}
            stroke="var(--border)"
            strokeDasharray="3 4"
          />
        ))}
        {[previous, series].map(
          (line, i) =>
            line && (
              <g
                key={i}
                color={
                  i ? "var(--accent-foreground)" : "var(--muted-foreground)"
                }
              >
                <polyline
                  points={points(line)
                    .map((p) => p.join(","))
                    .join(" ")}
                  stroke="currentColor"
                  fill="none"
                  strokeWidth={3}
                  strokeDasharray={i ? undefined : "6 6"}
                />
                {line.length <= 31 &&
                  points(line).map(([x, y], j) => (
                    <circle key={j} cx={x} cy={y} r={4} fill="currentColor">
                      <title>{money(line[j])}</title>
                    </circle>
                  ))}
              </g>
            ),
        )}
      </svg>
      <div className="flex justify-between text-label-md">
        <span>{period[0]}</span>
        <span>Peak {money(Math.max(...series))}</span>
        <span>{period[1]}</span>
      </div>
      <details className="mt-3">
        <summary>Daily figures</summary>
        <div className="max-h-52 overflow-auto">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Current</th>
                {previous && <th>Previous</th>}
              </tr>
            </thead>
            <tbody>
              {series.map((amount, i) => (
                <tr key={i}>
                  <td>
                    {new Date(Date.parse(period[0]) + 86400000 * i)
                      .toISOString()
                      .slice(0, 10)}
                  </td>
                  <td>{money(amount)}</td>
                  {previous && <td>{money(previous[i])}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
export function Analytics({ data }: { data: DashboardData }) {
  const s = data.sales;
  if (!s)
    return (
      <Card>
        <h2>Revenue performance and order stages</h2>
        <p>Unavailable · Awaiting sales and accounting data.</p>
      </Card>
    );
  return (
    <Card>
      <Trend sales={s} period={data.metrics.revenue.period} />
      <div className="grid gap-5 md:grid-cols-2 my-4 border-y py-4">
        <div>
          <Split
            title="Business verticals"
            values={{
              "3D printing":
                s.verticals["Printed products"] +
                s.verticals["Custom manufacturing"],
              "Private-label filament": s.verticals.Filament,
            }}
          />
          <p className="mt-2">
            3D printing includes {money(s.verticals["Printed products"])} in
            products and {money(s.verticals["Custom manufacturing"])} in custom
            work.
          </p>
        </div>
        <Split title="Sales by channel" values={s.channels} />
      </div>
      <h3>Order stages</h3>
      <div className="flex gap-2 flex-wrap mt-2">
        {Object.entries(s.stages).map(([k, v]) => (
          <span
            key={k}
            className="rounded-control bg-muted py-1 px-2 text-label-md"
          >
            {k} · {v}
          </span>
        ))}
      </div>
    </Card>
  );
}
