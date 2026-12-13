"use client";
import { Dashboard } from "../dashboard";
import {
  useCallback,
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";
import Link from "next/link";
import {
  Bell,
  Menu,
  CalendarDays,
  MapPin,
  ArrowUpRight,
  ChevronDown,
  CalendarRange,
  ArrowLeft,
  SlidersHorizontal,
} from "lucide-react";
import { BrandLogo } from "./brand";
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
import "./workspace.css";
import { Sidebar, SectionMark } from "./sidebar";
import { restore, signOut } from "./auth";

function usePeriodState() {
  const [liveDay] = useState(() => indianDay());
  const [demoDay, setDemoDay] = useState(false);
  const today = demoDay ? "2026-12-13" : liveDay;
  const [year, setYear] = useState(() => financialYear(today));
  const [preset, setPreset] = useState("Last 30 days");
  const [custom, setCustom] = useState(() => period("Today", today));
  return {
    today,
    setDemoDay,
    year,
    setYear,
    preset,
    setPreset,
    custom,
    setCustom,
  };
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
  const adminDashboard = dashboard && user.role_codes.includes("admin");
  const { setYear, setPreset, setDemoDay } = usePeriod();
  const onDemo = useCallback(
    (demo: boolean) => {
      setDemoDay(demo);
      setYear(financialYear(demo ? "2026-12-13" : indianDay()));
      setPreset(demo ? "Last 7 days" : "Last 30 days");
    },
    [setDemoDay, setYear, setPreset],
  );
  useEffect(() => () => setDemoDay(false), [setDemoDay, route, branch?.id]);

  return (
    <PageContainer
      id="content"
      className={adminDashboard ? "dashboard-page" : "lg:p-8"}
      tabIndex={-1}
    >
      <Breadcrumbs
        items={[
          { label: "Workspace", href: "/app/dashboard" },
          ...(group && !dashboard ? [{ label: group.label }] : []),
          { label: title },
        ]}
      />
      <div className="erp-banner">
        <div className="erp-label">
          {dashboard
            ? "Enterprise ERP"
            : (group?.label ?? "Personal workspace")}
        </div>
        <PageHeader title={title} />
        {dashboard ? (
          <div className="mt-8 flex flex-wrap gap-x-7 gap-y-4 sm:max-w-[58%]">
            <div className="min-w-0">
              <div className="flex gap-2 items-center text-[#d0dcf2] text-label-lg">
                <MapPin />
                Branch
              </div>
              <p className="mt-1.5 text-title-lg wrap-anywhere">
                {branch?.name ?? "No branch selected"}
              </p>
            </div>
            <div>
              <div className="flex gap-2 items-center text-[#d0dcf2] text-label-lg">
                <CalendarDays />
                Financial year {year}–{year + 1}
              </div>
              <p className="mt-1.5 text-title-lg">
                {range.from} – {range.to}
              </p>
            </div>
          </div>
        ) : (
          <Link
            href="/app/dashboard"
            className="inline-flex items-center gap-2 mt-7 text-label-lg hover:underline focus-visible:outline-white"
          >
            <ArrowLeft />
            Back to dashboard
          </Link>
        )}
      </div>
      {adminDashboard &&
        (branch ? (
          <Dashboard
            key={branch.id}
            branch={branch.id}
            userId={user.id}
            start={range.from}
            end={range.to}
            onDemo={onDemo}
          />
        ) : (
          <p>Select an authorized branch to view analytics.</p>
        ))}
      {dashboard ? (
        <section className="pt-2">
          <div className="flex items-center justify-between gap-2 mb-5">
            <h2 className="text-headline-md tracking-tight">
              Workspace shortcuts
            </h2>
            <Link
              href="/app/profile"
              className="inline-flex items-center gap-1 text-accent-foreground text-label-lg hover:underline"
            >
              My profile
              <ArrowUpRight />
            </Link>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {groups
              .filter((g) => !["overview", "external"].includes(g.id))
              .map((g) => (
                <Link
                  key={g.id}
                  prefetch={false}
                  href={g.children[0].route}
                  className="erp-tile flex items-center sm:items-start sm:flex-col gap-4 sm:gap-6 relative p-5 lg:p-6"
                >
                  <span className="tile-mark p-3 rounded-xl">
                    <SectionMark group={g} />
                  </span>
                  <span className="pr-4">
                    <span className="block text-title-lg tracking-tight">
                      {g.label}
                    </span>
                    <span className="block mt-1 text-muted-foreground text-label-lg">
                      {g.children[0].label}
                    </span>
                  </span>
                  <ArrowUpRight className="tile-arrow absolute right-4 sm:top-6 text-muted-foreground" />
                </Link>
              ))}
          </div>
        </section>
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
        <section>
          <p className="text-muted-foreground mb-6">
            {title} is planned for a future milestone.
          </p>
          {group && group.children.length > 1 && (
            <>
              <h2 className="text-headline-md mb-4">More in {group.label}</h2>
              <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
                {group.children
                  .filter(
                    (c) => c.route !== route && c.availability !== "disabled",
                  )
                  .map((c) => (
                    <Link
                      href={c.route}
                      prefetch={false}
                      key={c.id}
                      className="erp-tile flex items-center justify-between p-6 gap-3 text-title-lg"
                    >
                      {c.label}
                      <ArrowUpRight className="tile-arrow text-muted-foreground" />
                    </Link>
                  ))}
              </div>
            </>
          )}
        </section>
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

  const selection = preset === "Custom range" ? custom : period(preset, today);
  const range = {
    from: selection.from,
    to: selection.to > today ? today : selection.to,
  };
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
          if (key.startsWith("pw-branch-") || key.startsWith("pw-dashboard-"))
            sessionStorage.removeItem(key);
        location.reload();
      }
    }
    window.addEventListener("storage", sync);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const filters = [
    {
      id: "year",
      Icon: CalendarDays,
      child: (
        <Select
          aria-label="Financial year"
          className="max-w-44"
          value={year}
          onChange={(e) => {
            const fy = Number(e.target.value);
            setYear(fy);
            setPreset("Custom range");
            setCustom({
              from: fy + "-04-01",
              to: fy === current ? today : fy + 1 + "-03-31",
            });
          }}
          options={Array.from({ length: 6 }, (_, i) => ({
            value: String(current - i),
            label: "FY " + (current - i) + "–" + (current - i + 1),
          }))}
        />
      ),
    },
    { id: "branch", Icon: MapPin, child: control },
    {
      id: "dates",
      Icon: CalendarRange,
      child: (
        <Select
          aria-label="Date range"
          className="max-w-52"
          options={presets.map((value) => ({ label: value, value }))}
          value={preset}
          onChange={(e) => {
            const next = e.target.value;
            setPreset(next);
            if (next === "Custom range") {
              setCustom(range);
            } else {
              setYear(
                financialYear(
                  next === "Current financial year"
                    ? today
                    : period(next, today).to,
                ),
              );
            }
          }}
        />
      ),
    },
  ];
  return (
    <Context.Provider value={{ user, branch, year, range }}>
      <div className="erp flex min-h-dvh">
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
          <header className="erp-bar sticky top-0 z-20 flex items-center gap-1 lg:gap-3 px-2 lg:px-6 min-h-[68px] md:min-h-[76px] border-b">
            <div className="md:hidden">
              <Drawer
                title={<BrandLogo />}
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
            <div className="hidden xl:flex gap-3 flex-1 min-w-0">
              {filters.map(({ id, Icon, child }) => {
                return (
                  <div key={id} className="erp-filter">
                    <Icon />
                    {child}
                    <ChevronDown />
                  </div>
                );
              })}
            </div>
            <div className="xl:hidden">
              <Popover
                title="Workspace filters"
                trigger={
                  <IconButton label="Workspace filters">
                    <SlidersHorizontal />
                  </IconButton>
                }
              >
                <div className="grid gap-3">
                  {filters.map(({ id, child }) => (
                    <div key={id}>{child}</div>
                  ))}
                </div>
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
                modal={false}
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
                  max: today,
                  onChange: (e) => {
                    if (
                      e.target.value >= custom.from &&
                      e.target.value <= today
                    ) {
                      setYear(financialYear(e.target.value));
                      setCustom({ ...custom, to: e.target.value });
                    }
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
