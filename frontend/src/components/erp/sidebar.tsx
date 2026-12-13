"use client";
import Link from "next/link";
import { useState } from "react";
import {
  LayoutDashboard,
  Users,
  Package,
  Factory,
  Warehouse,
  Landmark,
  Settings,
  ExternalLink,
  ChevronDown,
  PanelLeftClose,
  type LucideIcon,
} from "lucide-react";
import { Tooltip, IconButton } from "@/components/ui";
import { Popover } from "@/components/feedback";
import { cn } from "@/lib/utils";
import type { Group } from "@/lib/navigation";
import { BrandLogo } from "./brand";

// Solid silhouettes keep the interior gaps visible at 20px, even on the selected rail.
const icons: Record<string, { outline: LucideIcon; solid: string }> = {
  dashboard: {
    outline: LayoutDashboard,
    solid: "M3 3h8v10H3zM13 3h8v6h-8zM3 15h8v6H3zM13 11h8v10h-8z",
  },
  users: {
    outline: Users,
    solid:
      "M9 3a4 4 0 1 0 0 8 4 4 0 1 0 0-8M1 20v-2c0-6 16-6 16 0v2zM14 3a4 4 0 1 1 0 8 6 6 0 0 0 0-8M17 13c4 .4 6 2 6 5v2h-4v-2q0-3-2-5",
  },
  box: {
    outline: Package,
    solid:
      "M12 1.5 21 6.5 12 11 3 6.5zM2.5 8.5 11 13v9L2.5 17.5zM21.5 8.5 13 13v9l8.5-4.5z",
  },
  factory: {
    outline: Factory,
    solid:
      "M2 21V3h4l1 9 7-4v4l8-4v13zM5 16v2h3v-2zM11 16v2h3v-2zM17 16v2h3v-2z",
  },
  warehouse: {
    outline: Warehouse,
    solid:
      "M2 21V6l10-4 10 4v15h-3V10H5v11zM7 12h10v2H7zM7 16h10v2H7zM7 20h10v1H7z",
  },
  finance: {
    outline: Landmark,
    solid:
      "M2 7l10-5 10 5v2H2zM4 11h3v7H4zM10.5 11h3v7h-3zM17 11h3v7h-3zM2 20h20v2H2z",
  },
  settings: {
    outline: Settings,
    solid:
      "M10 2h4l.7 2.5 2 .9L19 4l2.8 3-1.4 2.2.6 1.5 2 .6v3.4l-2.6.7-.8 1.6 1 2-3 2.5-2.1-1.4-1.6.5-.6 2.4H10l-.7-2.6-2-.9L5 21l-2.7-3 1.3-2.3-.6-1.5-2-.6v-3.4l2.6-.7.8-1.6-1-2 3-2.5L8.5 5l1-.5zM12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 1 0 0-7",
  },
  external: {
    outline: ExternalLink,
    solid: "M3 4h8v3H6v11h11v-5h3v8H3zM13 2h9v9l-3.5-3.5-7 7-2-2 7-7z",
  },
};
export function SectionMark({ group }: { group: Group }) {
  const Icon = icons[group.icon].outline;
  return <Icon aria-hidden />;
}
type Props = {
  groups: Group[];
  route: string;
  compact?: boolean;
  toggle?: () => void;
  close?: () => void;
};
function Section({
  group,
  route,
  compact,
  close,
}: { group: Group } & Pick<Props, "route" | "compact" | "close">) {
  const { outline: Icon, solid } = icons[group.icon];
  const active = group.children.some((item) => item.route === route);
  const icon = active ? (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      className="size-icon shrink-0 text-accent-foreground"
      fill="currentColor"
    >
      <path fillRule="evenodd" d={solid} />
    </svg>
  ) : (
    <Icon className="text-muted-foreground" />
  );
  const [open, setOpen] = useState(active || group.id === "external");
  const links = (
    <div className="space-y-1">
      {group.children.map((item) => (
        <Link
          key={item.id}
          href={item.route}
          prefetch={false}
          aria-current={item.route === route ? "page" : undefined}
          aria-disabled={item.availability === "disabled"}
          onClick={(e) => {
            if (item.availability === "disabled") e.preventDefault();
            else close?.();
          }}
          className="flex items-center gap-2 rounded-control px-3 min-h-11 lg:min-h-9 hover:bg-hover aria-[current=page]:bg-selected aria-[current=page]:text-accent-foreground aria-[current=page]:font-semibold"
        >
          <span aria-hidden className="size-1.5 rounded-full bg-current" />
          {item.label}
        </Link>
      ))}
    </div>
  );
  if (compact)
    return (
      <Popover
        title={group.label}
        trigger={
          <IconButton
            label={group.label}
            className={cn(
              "w-full",
              active && "bg-selected text-accent-foreground",
            )}
          >
            {icon}
          </IconButton>
        }
      >
        <p className="text-title-md mb-2">{group.label}</p>
        {links}
      </Popover>
    );
  return (
    <div>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex w-full items-center gap-2.5 rounded-control px-2.5 min-h-11 text-left hover:bg-hover"
      >
        {icon}
        <span className="flex-1">{group.label}</span>
        <ChevronDown className={open ? "rotate-180" : ""} />
      </button>
      {open && <div className="pl-5 py-1">{links}</div>}
    </div>
  );
}
export function Sidebar({ groups, route, compact, toggle, close }: Props) {
  return (
    <div className="flex flex-col h-full gap-3">
      {!close && (
        <div className="flex min-h-[76px] shrink-0 items-center justify-between px-1 border-b border-inherit">
          {!compact && <BrandLogo className="w-40" />}
          {toggle && (
            <Tooltip content={compact ? "Expand sidebar" : "Collapse sidebar"}>
              <IconButton
                label={compact ? "Expand sidebar" : "Collapse sidebar"}
                className={
                  compact ? "w-full min-w-0 lg:min-w-0 px-0" : undefined
                }
                onClick={toggle}
              >
                {compact ? (
                  <BrandLogo variant="monogram" />
                ) : (
                  <PanelLeftClose />
                )}
              </IconButton>
            </Tooltip>
          )}
        </div>
      )}
      <nav
        aria-label="ERP navigation"
        className="flex flex-col gap-1 overflow-y-auto flex-1 pb-4 text-label-lg text-sidebar-foreground"
      >
        {groups.map((g) => (
          <div
            key={g.id}
            className={
              g.id === "external" ? "mt-auto border-t pt-3" : undefined
            }
          >
            {compact ? (
              <Tooltip content={g.label}>
                <div>
                  <Section group={g} route={route} compact />
                </div>
              </Tooltip>
            ) : (
              <Section group={g} route={route} close={close} />
            )}
          </div>
        ))}
      </nav>
    </div>
  );
}
