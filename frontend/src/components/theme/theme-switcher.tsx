"use client";
import { Sun, Moon, Monitor } from "lucide-react";
import { useTheme } from "next-themes";
import { ToggleGroup } from "radix-ui";
import { useSyncExternalStore } from "react";
const subscribe = () => () => {};
const modes = [
  ["light", Sun],
  ["dark", Moon],
  ["system", Monitor],
] as const;
export function ThemeSwitcher() {
  const { theme, setTheme } = useTheme();
  const mounted = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  return (
    <ToggleGroup.Root
      aria-label="Theme"
      type="single"
      value={mounted ? theme : "light"}
      onValueChange={(value) => {
        if (value) setTheme(value);
      }}
      className="inline-flex rounded-control border bg-muted p-1"
    >
      {modes.map(([name, Icon]) => (
        <ToggleGroup.Item
          key={name}
          value={name}
          aria-label={name + " theme"}
          className="flex items-center justify-center gap-1 min-h-11 min-w-11 lg:min-h-8 lg:min-w-9 rounded-control px-2 text-label-md capitalize text-muted-foreground data-[state=on]:bg-card data-[state=on]:text-accent-foreground data-[state=on]:shadow-sm"
        >
          <Icon />
          <span className="hidden sm:inline">{name}</span>
        </ToggleGroup.Item>
      ))}
    </ToggleGroup.Root>
  );
}
