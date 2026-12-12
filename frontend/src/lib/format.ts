type Numeric = string | number | null | undefined;
const missing = "—";
function decimal(value: Numeric) {
  if (value == null) return null;
  const raw = String(value).trim();
  return /^[+-]?(?:\d+\.?\d*|\.\d+)$/.test(raw) && Number.isFinite(Number(raw))
    ? raw
    : null;
}
const rupees = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
});
const indian = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 6 });
function display(value: Numeric, formatter: Intl.NumberFormat, suffix = "") {
  const raw = decimal(value);
  // Intl accepts decimal strings directly, preserving backend precision.
  return raw === null
    ? missing
    : formatter.format(raw as Intl.StringNumericLiteral) + suffix;
}
export const formatCurrency = (value: Numeric) => display(value, rupees);
export const formatNumber = (value: Numeric) => display(value, indian);
export const formatPercentage = (value: Numeric) => display(value, indian, "%");
export function formatPrinterProgress(value: Numeric) {
  const raw = decimal(value);
  return raw !== null && Number(raw) >= 0 && Number(raw) <= 100
    ? formatPercentage(raw)
    : missing;
}
export function formatWeight(grams: Numeric, unit: "g" | "kg" = "g") {
  const raw = decimal(grams);
  if (raw === null || Number(raw) < 0) return missing;
  return display(unit === "kg" ? Number(raw) / 1000 : raw, indian, " " + unit);
}
export function formatSpools(value: Numeric) {
  const n = Number(decimal(value) ?? NaN);
  return Number.isSafeInteger(n) && n >= 0
    ? display(n, indian, n === 1 ? " spool" : " spools")
    : missing;
}
export function formatDuration(seconds: Numeric) {
  const n = Number(decimal(seconds) ?? NaN);
  if (!Number.isSafeInteger(n) || n < 0) return missing;
  return [
    n >= 3600 ? Math.floor(n / 3600) + "h" : "",
    n >= 60 ? Math.floor((n % 3600) / 60) + "m" : "",
    n % 60 || n === 0 ? (n % 60) + "s" : "",
  ]
    .filter(Boolean)
    .join(" ");
}
type DateValue = Date | string | number | null | undefined;
function dateText(value: DateValue, includeTime: boolean) {
  if (value == null || value === "") return missing;
  if (typeof value === "string") {
    const day = value.slice(0, 10);
    const parsed = new Date(day + "T00:00:00Z");
    if (
      !/^\d{4}-\d{2}-\d{2}($|T)/.test(value) ||
      isNaN(parsed.getTime()) ||
      parsed.toISOString().slice(0, 10) !== day
    )
      return missing;
  }
  const date = new Date(value);
  if (isNaN(date.getTime())) return missing;
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: includeTime ? "short" : undefined,
    timeZone: "Asia/Kolkata",
  }).format(date);
}
export const formatDate = (value: DateValue) => dateText(value, false);
export const formatDateTime = (value: DateValue) => dateText(value, true);
