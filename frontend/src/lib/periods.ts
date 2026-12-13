export const presets = [
  "Today",
  "Yesterday",
  "Last month",
  "Last 7 days",
  "Last 30 days",
  "Current month",
  "Current financial year",
  "Custom range",
];
export function indianDay(now = new Date()) {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(now);
}
export function financialYear(day: string) {
  return Number(day.slice(0, 4)) - (Number(day.slice(5, 7)) < 4 ? 1 : 0);
}
export function period(preset: string, day: string) {
  const year = financialYear(day);
  if (preset === "Current financial year")
    return { from: year + "-04-01", to: year + 1 + "-03-31" };
  if (preset === "Current month")
    return { from: day.slice(0, 8) + "01", to: day };
  const start = new Date(day + "T00:00:00Z");
  if (preset === "Yesterday" || preset === "Last month") {
    start.setUTCDate(preset === "Yesterday" ? start.getUTCDate() - 1 : 0);
    const to = start.toISOString().slice(0, 10);
    return { from: preset === "Yesterday" ? to : to.slice(0, 8) + "01", to };
  }
  start.setUTCDate(
    start.getUTCDate() -
      (preset === "Last 30 days" ? 29 : preset === "Last 7 days" ? 6 : 0),
  );
  return { from: start.toISOString().slice(0, 10), to: day };
}
