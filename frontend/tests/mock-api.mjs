import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
const sessions = new Map();
const branches = [
  { id: "north", name: "North Studio" },
  { id: "south", name: "South Studio" },
  { id: "other", name: "Other branch" },
].map((b) => ({ ...b, organization_id: "test" }));
function issue(session) {
  const access = randomUUID(),
    refresh = randomUUID();
  sessions.set(access, session);
  sessions.set(refresh, session);
  session.access = access;
  session.refresh = refresh;
  return { access, refresh };
}
createServer(async (req, res) => {
  const path = req.url.split("?")[0].replace("/api/v1/", "");
  function send(code, data = {}) {
    res.writeHead(code, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  }
  let body = "";
  for await (const chunk of req) body += chunk;
  const data = JSON.parse(body || "{}");
  if (path === "auth/login/") {
    const role = data.email.split("@")[0];
    if (role === "invalid") return send(401);
    if (role === "offline") return send(503);
    const user = {
      id: role,
      full_name: "Alex Example",
      email: data.email,
      is_active: true,
      user_type: role === "customer" ? "customer" : "staff",
      role_codes: [role],
      default_branch_id: "north",
      organization_id: "test",
      branch_access: [{ branch_id: "north" }, { branch_id: "south" }],
      effective_permissions:
        role === "admin"
          ? [
              "customers.view",
              "orders.view",
              "orders.create",
              "production.view",
              "inventory.view",
              "branches.view",
              "accounting.view",
              "users.view",
              "portal.orders.view",
            ]
          : ["branches.view", "customers.view"],
    };
    const grants = {
      sales: [
        "customers.view",
        "orders.view",
        "orders.create",
        "inventory.view",
      ],
      factory_operations: [
        "orders.view",
        "inventory.view",
        "production.view",
        "production.manage",
      ],
      warehouse_management: [
        "orders.view",
        "inventory.view",
        "production.view",
        "inventory.adjust",
      ],
      accounts: [
        "customers.view",
        "orders.view",
        "accounting.view",
        "accounting.manage",
      ],
    };
    if (grants[role])
      user.effective_permissions = ["branches.view", ...grants[role]];
    if (role === "single") user.branch_access = [];
    if (role === "empty") {
      user.branch_access = [];
      user.default_branch_id = "";
    }
    const session = { role, user };
    return send(200, { user, ...issue(session) });
  }
  if (path === "auth/refresh/") {
    const session = sessions.get(data.refresh);
    if (
      !session ||
      session.refresh !== data.refresh ||
      session.role === "expired"
    )
      return send(401);
    session.renewed = true;
    return send(200, issue(session));
  }
  const key = req.headers.authorization?.split(" ")[1];
  const session = sessions.get(key);
  if (
    !session ||
    key !== session.access ||
    (!session.renewed && ["expired", "renew"].includes(session.role))
  )
    return send(401);
  if (session.role === "forbidden") return send(403);
  if (path === "dashboard/") {
    if (session.role !== "admin") return send(403);
    const q = Object.fromEntries(
      new URL(req.url, "http://localhost").searchParams,
    );
    if (q.branch === "south") return send(503);
    if (q.mode === "demo")
      await new Promise((resolve) => setTimeout(resolve, 300));
    const response = execFileSync(
      "python3",
      ["-B", "tests/dashboard_fixture.py"],
      { input: JSON.stringify(q), encoding: "utf8" },
    );
    return send(200, JSON.parse(response));
  }
  if (path === "auth/me/") return send(200, session.user);
  if (path === "branches/" && session.user.email === "admin@dashboard.invalid")
    return send(200, {
      count: 1,
      results: [{ ...branches[0], name: "PrintingWorld HQ" }],
      next: null,
    });
  if (path === "branches/")
    return session.role === "failure"
      ? send(503)
      : send(200, { count: 3, results: branches, next: null });
  if (path === "auth/logout/" && data.refresh === session.refresh) {
    sessions.delete(session.refresh);
    sessions.delete(key);
    return send(200);
  }
  send(404);
}).listen(3191, "127.0.0.1");
