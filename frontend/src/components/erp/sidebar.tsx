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
  PanelLeftOpen,
  type LucideIcon,
} from "lucide-react";
import { Tooltip, IconButton } from "@/components/ui";
import { Popover } from "@/components/feedback";
import { cn } from "@/lib/utils";
import type { Group } from "@/lib/navigation";
import { Brand } from "./brand";
const icons: Record<string, LucideIcon> = {
  dashboard: LayoutDashboard,
  users: Users,
  box: Package,
  factory: Factory,
  warehouse: Warehouse,
  finance: Landmark,
  settings: Settings,
  external: ExternalLink,
};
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
  const Icon = icons[group.icon];
  const active = group.children.some((item) => item.route === route);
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
            <Icon />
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
        className="flex w-full items-center gap-2 rounded-control px-2 min-h-11 lg:min-h-10 text-left hover:bg-hover"
      >
        <Icon />
        <span className="flex-1">{group.label}</span>
        <ChevronDown className={open ? "rotate-180" : ""} />
      </button>
      {open && <div className="pl-3">{links}</div>}
    </div>
  );
}
export function Sidebar({ groups, route, compact, toggle, close }: Props) {
  return (
    <div className="flex flex-col h-full gap-3">
      {!close && (
        <div className="flex h-header shrink-0 items-center justify-between px-2">
          {!compact && <Brand />}
          {toggle && (
            <Tooltip content={compact ? "Expand sidebar" : "Collapse sidebar"}>
              <IconButton
                label={compact ? "Expand sidebar" : "Collapse sidebar"}
                onClick={toggle}
              >
                {compact ? <PanelLeftOpen /> : <PanelLeftClose />}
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
