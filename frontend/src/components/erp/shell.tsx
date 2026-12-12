"use client";
import { createContext, useContext, useEffect, useState } from "react";
import Link from "next/link";
import {
  Bell,
  Menu,
  CalendarDays,
  MapPin,
  ArrowUpRight,
  Layers,
  SlidersHorizontal,
} from "lucide-react";
import { useRouter } from "next/navigation";
import type { AuthUser } from "@/types/auth";
import { availableBranches } from "@/lib/auth/actions";
import { financialYear, indianDay, period, presets } from "@/lib/periods";
import type { Group } from "@/lib/navigation";
import { cn } from "@/lib/utils";
import { Avatar, Button, IconButton } from "@/components/ui";
import {
  Card,
  PageContainer,
  PageHeader,
  Breadcrumbs,
  DescriptionList,
} from "@/components/layout";
import {
  Drawer,
  DropdownMenu,
  EmptyState,
  Popover,
  Toast,
} from "@/components/feedback";
import { DateRangePicker, Select } from "@/components/forms";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import { Sidebar } from "./sidebar";
import { restore, signOut } from "./auth";

function usePeriodState() {
  const [today] = useState(() => indianDay());
  const [year, setYear] = useState(() => financialYear(today));
  const [preset, setPreset] = useState("Last 30 days");
  const [custom, setCustom] = useState(() => period("Today", today));
  return { today, year, setYear, preset, setPreset, custom, setCustom };
}
const PeriodContext = createContext<ReturnType<typeof usePeriodState> | null>(
  null,
);
export function PeriodProvider({ children }: { children: React.ReactNode }) {
  const value = usePeriodState();
  return (
    <PeriodContext.Provider value={value}>{children}</PeriodContext.Provider>
  );
}
function usePeriod() {
  const value = useContext(PeriodContext);
  if (!value) throw new Error("Period provider required");
  return value;
}
type BranchChoice = { id: string; name: string };
type Workspace = {
  user: AuthUser;
  branch?: BranchChoice;
  year: number;
  range: { from: string; to: string };
};
const Context = createContext<Workspace | null>(null);
export function useWorkspace() {
  const workspace = useContext(Context);
  if (!workspace) throw new Error("Workspace provider required");
  return workspace;
}
function useBranches(user: AuthUser) {
  const [list, setList] = useState<BranchChoice[]>([]);
  const [status, setStatus] = useState("Loading branches…");
  const [attempt, retry] = useState(0);
  const [id, select] = useState("");
  const key = "pw-branch-" + user.id;
  useEffect(() => {
    let active = true;
    async function load() {
      if (!user.effective_permissions.includes("branches.view")) {
        setStatus("No branch access");
        return;
      }
      setList([]);
      setStatus("Loading branches…");
      let result = await availableBranches();
      if (result.error === 401) {
        const state = await restore();
        if (!active) return;
        if (state === "expired") {
          location.replace("/login");
          return;
        }
        if (state === "ok") result = await availableBranches();
      }
      if (!active) return;
      if (!result.branches) {
        setStatus(
          result.error === 403 ? "No branch access" : "Branches unavailable",
        );
        return;
      }
      const branches = result.branches;
      const saved = sessionStorage.getItem(key);
      const selected =
        branches.find((b) => b.id === saved) ??
        branches.find((b) => b.id === user.default_branch_id) ??
        branches[0];
      setList(branches);
      select(selected?.id ?? "");
      setStatus(branches.length ? "" : "No branches");
      if (saved !== selected?.id) sessionStorage.removeItem(key);
    }
    load().catch(() => {
      if (active) setStatus("Branches unavailable");
    });
    return () => {
      active = false;
    };
  }, [attempt, key, user]);
  return {
    branch: list.find((b) => b.id === id),
    control:
      status === "Branches unavailable" ? (
        <Button variant="secondary" onClick={() => retry(attempt + 1)}>
          Retry branches
        </Button>
      ) : (
        <Select
          aria-label="Branch"
          className="max-w-48"
          disabled={list.length < 2}
          value={id}
          onChange={(e) => {
            select(e.target.value);
            sessionStorage.setItem(key, e.target.value);
          }}
          options={
            status
              ? [{ value: "", label: status }]
              : list.map((b) => ({ value: b.id, label: b.name }))
          }
        />
      ),
  };
}
function WorkspaceContent({
  groups,
  route,
}: {
  groups: Group[];
  route: string;
}) {
  const { user, branch, year, range } = useWorkspace();
  const group = groups.find((g) => g.children.some((c) => c.route === route));
  const title =
    group?.children.find((c) => c.route === route)?.label ?? "Profile";
  const dashboard = route === "/app/dashboard";
  return (
    <PageContainer id="content" tabIndex={-1}>
      <Breadcrumbs
        items={[
          { label: "Workspace", href: "/app/dashboard" },
          ...(group && !dashboard ? [{ label: group.label }] : []),
          { label: title },
        ]}
      />
      <PageHeader
        title={title}
        description={
          dashboard ? "Your current workspace and reporting period." : undefined
        }
      />
      {dashboard ? (
        <>
          <div className="grid gap-gutter sm:grid-cols-2">
            <Card>
              <div className="flex items-center gap-2 text-muted-foreground text-label-lg">
                <MapPin />
                Branch
              </div>
              <p className="mt-3 text-headline-sm wrap-anywhere">
                {branch?.name ?? "No branch selected"}
              </p>
            </Card>
            <Card>
              <div className="flex items-center gap-2 text-muted-foreground text-label-lg">
                <CalendarDays />
                Financial year {year}–{year + 1}
              </div>
              <p className="mt-3 text-headline-sm">
                {range.from} – {range.to}
              </p>
            </Card>
          </div>
          <Card className="p-6">
            <div className="flex items-center gap-3">
              <span className="p-2 bg-accent text-accent-foreground rounded-card">
                <Layers />
              </span>
              <h2 className="text-title-lg">Workspace shortcuts</h2>
            </div>
            <div className="mt-4 divide-y">
              {groups
                .filter((g) => !["overview", "external"].includes(g.id))
                .map((g) => (
                  <Link
                    key={g.id}
                    href={g.children[0].route}
                    prefetch={false}
                    className="flex min-h-12 items-center justify-between gap-2 hover:bg-hover"
                  >
                    <span>{g.label}</span>
                    <span className="flex items-center gap-1 text-accent-foreground text-label-lg">
                      {g.children[0].label}
                      <ArrowUpRight />
                    </span>
                  </Link>
                ))}
              <Link
                href="/app/profile"
                className="flex min-h-12 items-center justify-between text-accent-foreground"
              >
                My profile
                <ArrowUpRight />
              </Link>
            </div>
          </Card>
        </>
      ) : route === "/app/profile" ? (
        <Card className="wrap-anywhere">
          <DescriptionList
            items={[
              { label: "Name", value: user.full_name },
              { label: "Email", value: user.email },
              {
                label: "Roles",
                value: user.role_codes.join(", ").replaceAll("_", " "),
              },
            ]}
          />
        </Card>
      ) : (
        <Card>
          <EmptyState
            message={title + " is planned for a future milestone."}
            action={
              <Link href="/app/dashboard" className="text-accent-foreground">
                Back to dashboard
              </Link>
            }
          />
        </Card>
      )}
    </PageContainer>
  );
}
export function Shell({
  user,
  groups,
  route,
}: {
  user: AuthUser;
  groups: Group[];
  route: string;
}) {
  const router = useRouter();
  const [drawer, setDrawer] = useState(false);
  const [compact, setCompact] = useState(false);
  const { today, year, setYear, preset, setPreset, custom, setCustom } =
    usePeriod();
  const current = financialYear(today);

  const range = preset === "Custom range" ? custom : period(preset, today);
  const { branch, control } = useBranches(user);
  const name = user.full_name || user.email;
  const roles = user.role_codes.join(", ").replaceAll("_", " ");
  const settings = groups.some((g) =>
    g.children.some((item) => item.id === "settings"),
  );
  useEffect(() => {
    const stored = localStorage.getItem("pw-compact");
    const frame = requestAnimationFrame(() =>
      setCompact(
        matchMedia("(max-width: 1023px)").matches || stored === "true",
      ),
    );
    function sync(e: StorageEvent) {
      if (e.key === "pw-session") {
        for (const key of Object.keys(sessionStorage))
          if (key.startsWith("pw-branch-")) sessionStorage.removeItem(key);
        location.reload();
      }
    }
    window.addEventListener("storage", sync);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const filters = (
    <>
      <Select
        aria-label="Financial year"
        className="max-w-44"
        value={year}
        onChange={(e) => setYear(Number(e.target.value))}
        options={Array.from({ length: 6 }, (_, i) => ({
          value: String(current - i),
          label: "FY " + (current - i) + "–" + (current - i + 1),
        }))}
      />
      {control}
      <Select
        aria-label="Date range"
        className="max-w-52"
        options={presets.map((value) => ({ label: value, value }))}
        value={preset}
        onChange={(e) => setPreset(e.target.value)}
      />
    </>
  );
  return (
    <Context.Provider value={{ user, branch, year, range }}>
      <div className="flex min-h-dvh">
        <a
          href="#content"
          className="sr-only focus:not-sr-only focus:fixed focus:z-50 focus:bg-card"
        >
          Skip to content
        </a>
        <aside
          className={cn(
            "hidden md:block sticky top-0 h-dvh border-r px-2 bg-sidebar shrink-0",
            compact ? "w-rail" : "w-sidebar",
          )}
        >
          <Sidebar
            groups={groups}
            route={route}
            compact={compact}
            toggle={() => {
              localStorage.setItem("pw-compact", String(!compact));
              setCompact(!compact);
            }}
          />
        </aside>
        <div className="flex-1 min-w-0">
          <header className="sticky top-0 bg-card z-20 flex items-center gap-1 lg:gap-3 px-2 lg:px-6 min-h-header border-b">
            <div className="md:hidden">
              <Drawer
                title="PrintingWorld"
                open={drawer}
                onOpenChange={setDrawer}
                trigger={
                  <IconButton label="Open navigation">
                    <Menu />
                  </IconButton>
                }
              >
                <Sidebar
                  groups={groups}
                  route={route}
                  close={() => setDrawer(false)}
                />
              </Drawer>
            </div>
            <div className="hidden xl:flex gap-3 flex-1 min-w-0">{filters}</div>
            <div className="xl:hidden">
              <Popover
                title="Workspace filters"
                trigger={
                  <IconButton label="Workspace filters">
                    <SlidersHorizontal />
                  </IconButton>
                }
              >
                <div className="grid gap-3">{filters}</div>
              </Popover>
            </div>
            <div className="ml-auto flex items-center gap-1 lg:gap-2">
              <Popover
                title="Notifications"
                trigger={
                  <IconButton label="Notifications">
                    <Bell />
                  </IconButton>
                }
              >
                <EmptyState message="No notifications" />
              </Popover>
              <ThemeSwitcher />
              <DropdownMenu
                trigger={
                  <Button
                    variant="ghost"

                    className="px-1"
                  >
                    <span className="sr-only">User menu for {name}</span>
                    <span aria-hidden>
                      <Avatar name={name} />
                    </span>
                    <span className="hidden lg:block max-w-32 truncate text-left">
                      {name}
                      <span className="block truncate text-label-md text-muted-foreground capitalize">
                        {roles}
                      </span>
                    </span>
                  </Button>
                }
                items={[
                  {
                    label: "Profile",
                    onSelect: () => router.push("/app/profile"),
                  },
                  ...(settings
                    ? [
                        {
                          label: "Settings",
                          onSelect: () => router.push("/app/settings"),
                        },
                      ]
                    : []),
                  {
                    label: "Sign out",
                    onSelect: () =>
                      signOut().catch(() =>
                        Toast.error("Sign out failed. Please retry."),
                      ),
                  },
                ]}
              />
            </div>
          </header>
          {preset === "Custom range" && (
            <Card className="mx-4 mt-4">
              <DateRangePicker
                start={{
                  value: custom.from,
                  max: custom.to,
                  onChange: (e) => {
                    if (e.target.value && e.target.value <= custom.to)
                      setCustom({ ...custom, from: e.target.value });
                  },
                }}
                end={{
                  value: custom.to,
                  onChange: (e) => {
                    if (e.target.value >= custom.from)
                      setCustom({ ...custom, to: e.target.value });
                  },
                }}
              />
            </Card>
          )}
          <WorkspaceContent groups={groups} route={route} />
        </div>
      </div>
    </Context.Provider>
  );
}
