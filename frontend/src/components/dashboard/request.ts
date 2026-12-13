"use server";
import { api, tokens, ApiFailure } from "@/lib/auth/server";
import type { DashboardData, Query } from "./contracts";

export async function readDashboard(
  input: Query,
): Promise<{ data: DashboardData } | { error: number }> {
  const { access } = await tokens();
  if (!access) return { error: 401 };
  if (input.mode !== "demo" && input.mode !== "live") return { error: 400 };
  if (input.mode === "demo" && process.env.NODE_ENV !== "development")
    return { error: 403 };
  const { branch, mode, start, end, vertical, channel, compare } = input;
  const search = new URLSearchParams({
    branch,
    mode,
    start,
    end,
    vertical,
    channel,
    compare: String(compare),
  });
  try {
    const data = await api<DashboardData>("dashboard/?" + search, access);
    if (data.mode !== mode || data.scope.branch !== branch || !data.metrics)
      return { error: 503 };
    return {
      data: {
        ...data,
        demoAllowed: data.demoAllowed && process.env.NODE_ENV === "development",
      },
    };
  } catch (e) {
    return { error: e instanceof ApiFailure ? e.status : 503 };
  }
}
