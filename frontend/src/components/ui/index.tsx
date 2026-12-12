"use client";
import { Tooltip as Tip, Avatar as Face } from "radix-ui";
import { LoaderCircle } from "lucide-react";
import type { ComponentProps, ReactNode, ReactElement } from "react";
import { cn } from "@/lib/utils";

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <span role="status" className="inline-flex">
      <LoaderCircle className="animate-spin" />
      <span className="sr-only">{label}</span>
    </span>
  );
}
const variants = {
  primary: "bg-primary text-primary-foreground hover:enabled:bg-primary-hover",
  secondary: "border bg-card hover:enabled:bg-hover",
  ghost: "hover:enabled:bg-hover",
  destructive: "bg-destructive-bg text-destructive hover:enabled:underline",
};
type ButtonProps = ComponentProps<"button"> & {
  variant?: keyof typeof variants;
  loading?: boolean;
};
export function Button({
  className,
  variant = "primary",
  loading,
  disabled,
  children,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading}
      className={cn(
        "inline-flex min-h-11 lg:min-h-9 items-center justify-center gap-2 rounded-control px-3 text-label-lg transition-colors",
        variants[variant],
        className,
      )}
      {...props}
    >
      {loading && <Spinner />}
      {children}
    </button>
  );
}
export function IconButton({
  label,
  className,
  ...props
}: ButtonProps & { label: string }) {
  return (
    <Button
      variant="ghost"
      aria-label={label}
      className={cn("min-w-11 lg:min-w-9 px-2", className)}
      {...props}
    />
  );
}
export const tones = {
  neutral: "bg-secondary text-secondary-foreground",
  info: "bg-info-bg text-info",
  warning: "bg-warning-bg text-warning",
  success: "bg-success-bg text-success",
  error: "bg-destructive-bg text-destructive",
};
export type Tone = keyof typeof tones;
export function Badge({
  tone = "neutral",
  className,
  ...props
}: ComponentProps<"span"> & { tone?: Tone }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-badge px-2.5 py-0.5 text-label-md",
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}
export function StatusBadge({ status, tone }: { status: string; tone: Tone }) {
  return (
    <Badge tone={tone} data-tone={tone}>
      <span aria-hidden className="size-1.5 rounded-full bg-current" />
      {status}
    </Badge>
  );
}
export function Avatar({ name, src }: { name: string; src?: string }) {
  return (
    <Face.Root className="inline-flex size-9 items-center justify-center overflow-hidden rounded-full bg-accent text-accent-foreground text-label-lg">
      <Face.Image alt={name} src={src} className="size-full object-cover" />
      <Face.Fallback aria-label={name} role="img">
        {name
          .trim()
          .split(/\s+/)
          .slice(0, 2)
          .map((w) => w[0])
          .join("")
          .toUpperCase()}
      </Face.Fallback>
    </Face.Root>
  );
}
export function Separator() {
  return <hr className="border-border" />;
}
export function Tooltip({
  content,
  children,
}: {
  content: ReactNode;
  children: ReactElement;
}) {
  return (
    <Tip.Provider delayDuration={300}>
      <Tip.Root>
        <Tip.Trigger asChild>{children}</Tip.Trigger>
        <Tip.Portal>
          <Tip.Content sideOffset={6} className="floating text-body-sm">
            {content}
          </Tip.Content>
        </Tip.Portal>
      </Tip.Root>
    </Tip.Provider>
  );
}
export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      aria-hidden
      className={cn(
        "h-4 rounded-control bg-secondary animate-pulse",
        className,
      )}
    />
  );
}
const styles = {
  display: "text-display-lg-mobile sm:text-display-lg",
  h1: "text-headline-lg",
  h2: "text-headline-md",
  h3: "text-headline-sm",
  title: "text-title-lg",
  body: "text-body-md",
  small: "text-body-sm text-muted-foreground",
  label: "text-label-lg",
};
export function Typography({
  variant = "body",
  className,
  children,
}: {
  variant?: keyof typeof styles;
  className?: string;
  children: ReactNode;
}) {
  const Tag =
    variant === "h1" || variant === "h2" || variant === "h3" ? variant : "p";
  return <Tag className={cn(styles[variant], className)}>{children}</Tag>;
}
