import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { env } from "@/lib/env";
import type { AuthUser, AuthTokenResponse } from "@/types/auth";

export class ApiFailure extends Error {
  constructor(public status: number) {
    super("Service request failed");
  }
}
export async function api<T>(
  path: string,
  access?: string,
  body?: object,
): Promise<T> {
  const base = process.env.PRINTINGWORLD_API_URL || env.apiBaseUrl;
  try {
    const response = await fetch(base.replace(/\/+$/, "") + "/" + path, {
      method: body ? "POST" : "GET",
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(10000),
      headers: {
        "Content-Type": "application/json",
        ...(access ? { Authorization: "Bearer " + access } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) throw new ApiFailure(response.status);
    return await response.json();
  } catch (error) {
    throw error instanceof ApiFailure ? error : new ApiFailure(503);
  }
}
type Pair = Pick<AuthTokenResponse, "access" | "refresh">;
export async function tokens() {
  const jar = await cookies();
  return {
    access: jar.get("pw-access")?.value,
    refresh: jar.get("pw-refresh")?.value,
  };
}
export async function save(pair: Pair | null) {
  const jar = await cookies();
  for (const key of ["access", "refresh"] as const) {
    jar.set("pw-" + key, pair?.[key] ?? "", {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "lax",
      path: "/",
      ...(pair ? {} : { maxAge: 0 }),
    });
  }
}
const pending = new Map<string, Promise<Pair>>();
export async function rotate(refresh: string) {
  let flight = pending.get(refresh);
  if (!flight) {
    flight = api<Pair>("auth/refresh/", undefined, { refresh })
      .then((pair) => {
        if (!pair.access || !pair.refresh) throw new ApiFailure(401);
        return pair;
      })
      .finally(() => pending.delete(refresh));
    pending.set(refresh, flight);
  }
  return flight;
}
export async function currentUser() {
  const { access, refresh } = await tokens();
  if (!access && !refresh) redirect("/login");
  if (!access) return "renew";
  try {
    const user = await api<AuthUser>("auth/me/", access);
    if (
      !user.is_active ||
      !Array.isArray(user.effective_permissions) ||
      !Array.isArray(user.role_codes)
    )
      throw new ApiFailure(403);
    return user;
  } catch (e) {
    if (e instanceof ApiFailure && e.status === 401) return "renew";
    if (e instanceof ApiFailure && e.status === 403) redirect("/403");
    return "unavailable";
  }
}
