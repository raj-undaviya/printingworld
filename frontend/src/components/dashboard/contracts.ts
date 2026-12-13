export type DataMode = "live" | "demo";
export type Query = {
  mode: DataMode;
  branch: string;
  start: string;
  end: string;
  channel: string;
  vertical: string;
  compare: boolean;
};
export type Metric = {
  value: number | null;
  comparison: number | null;
  unit: string;
  availability: "available" | "unavailable";
  scope: string;
  source: DataMode;
  period: string[];
  updated: string | null;
};
export type Sales = {
  series: number[];
  previous?: number[];
  verticals: Record<string, number>;
  channels: Record<string, number>;
  stages: Record<string, number>;
  recent: {
    id: string;
    day: string;
    amount: number;
    channel: string;
    status: string;
  }[];
};
export type Plant = {
  queue: {
    id: string;
    printer: string | null;
    eta: string | null;
    state: string;
  }[];
  fleet: Record<string, number>;
  stock: {
    material: string;
    colour: string;
    lot: string;
    kg: number;
    spools: number;
    reserved: number;
    internal: number;
    sellable: number;
    status: string;
    incoming: number;
  }[];
  bills: number;
  purchases: { id: string; due: string }[];
  alerts: string[];
  activity: string[];
};
export type DashboardData = {
  mode: DataMode;
  demoAllowed: boolean;
  scope: {
    branch: string;
    organization: string;
    vertical: string;
    channel: string;
  };
  asOf: string;
  prior: string[] | null;
  metrics: Record<string, Metric>;
  sales: Sales | null;
  operations: Plant | null;
  target: {
    goal: number;
    start: string;
    end: string;
    days: number;
    pace: number | null;
    actual: number | null;
    remaining: number | null;
    achievement: number | null;
  } | null;
};
export const money = (value: number | null) =>
  value === null
    ? "—"
    : "₹" + value.toLocaleString("en-IN", { maximumFractionDigits: 2 });
