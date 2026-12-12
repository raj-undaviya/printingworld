"use server";
import { api, ApiFailure, save, rotate, tokens } from "./server";
import type {
  AuthTokenResponse,
  LoginCredentials,
  AuthUser,
} from "@/types/auth";
import type { Branch } from "@/types/organization";
import type { PaginatedResponse } from "@/types/api";

const unavailable = "The service is unavailable. Please try again.";
export async function signIn({ email, password }: LoginCredentials) {
  try {
    const result = await api<AuthTokenResponse>("auth/login/", undefined, {
      email: email.trim(),
      password,
    });
    if (!result.access || !result.refresh || !result.user?.is_active)
      return { error: unavailable };
    await save(result);
    return {
      destination:
        result.user.user_type === "customer" ? "/account" : "/app/dashboard",
    };
  } catch (e) {
    return {
      error:
        e instanceof ApiFailure && [400, 401, 403].includes(e.status)
          ? "Check your email and password."
          : unavailable,
    };
  }
}
export async function recover(email: string) {
  try {
    await api("auth/password-reset/", undefined, { email });
    return true;
  } catch {
    return false;
  }
}
export async function reset(token: string, password: string) {
  try {
    await api("auth/password-reset/confirm/", undefined, {
      token,
      new_password: password,
    });
    await save(null);
    return "";
  } catch (e) {
    return e instanceof ApiFailure && e.status === 400
      ? "Check your reset code and choose a stronger password."
      : unavailable;
  }
}
export async function renew() {
  const { refresh } = await tokens();
  if (refresh) {
    try {
      const pair = await rotate(refresh);
      await save(pair);
      return "ok";
    } catch (e) {
      if (!(e instanceof ApiFailure) || ![400, 401, 403].includes(e.status))
        return "unavailable";
    }
  }
  await save(null);
  return "expired";
}
export async function logout() {
  const { access, refresh } = await tokens();
  try {
    if (refresh) {
      try {
        if (!access) throw new ApiFailure(401);
        await api("auth/logout/", access, { refresh });
      } catch (e) {
        if (!(e instanceof ApiFailure) || e.status !== 401) throw e;
        const pair = await rotate(refresh);
        await api("auth/logout/", pair.access, { refresh: pair.refresh });
      }
    }
    return true;
  } catch {
    return false;
  } finally {
    await save(null);
  }
}
export async function availableBranches() {
  const { access } = await tokens();
  if (!access) return { error: 401 };
  try {
    const user = await api<AuthUser>("auth/me/", access);
    if (
      !user.is_active ||
      user.user_type !== "staff" ||
      !user.effective_permissions.includes("branches.view")
    )
      return { error: 403 };
    const ids = new Set([
      user.default_branch_id,
      ...user.branch_access.map((item) => item.branch_id),
    ]);
    const manage = user.effective_permissions.includes("branches.manage");
    const branches: Pick<Branch, "id" | "name">[] = [];
    let page = 1;
    while (true) {
      const data = await api<PaginatedResponse<Branch>>(
        "branches/?page_size=100&page=" + page,
        access,
      );
      for (const b of data.results) {
        if (
          (manage || ids.has(b.id)) &&
          (!user.organization_id || user.organization_id === b.organization_id)
        )
          branches.push({ id: b.id, name: b.name });
      }
      if (!data.next || !data.results.length || page * 100 >= data.count) break;
      page++;
    }
    return { branches };
  } catch (e) {
    return { error: e instanceof ApiFailure ? e.status : 503 };
  }
}
