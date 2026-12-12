import { Fragment, type ComponentProps, type ReactNode } from "react";
import { cn } from "@/lib/utils";
import { Typography } from "../ui";
type Block = ComponentProps<"div">;
export function PageContainer({ className, ...props }: ComponentProps<"main">) {
  return (
    <main
      className={cn(
        "max-w-[1440px] mx-auto min-w-0 p-gutter sm:p-margin space-y-6",
        className,
      )}
      {...props}
    />
  );
}
type HeaderProps = {
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
};
function Heading({
  title,
  description,
  actions,
  level,
}: HeaderProps & { level: "h1" | "h2" }) {
  return (
    <header className="flex flex-wrap gap-3 items-center justify-between">
      <div>
        <Typography variant={level}>{title}</Typography>
        {description && <Typography variant="small">{description}</Typography>}
      </div>
      {actions}
    </header>
  );
}
export function PageHeader(props: HeaderProps) {
  return <Heading {...props} level="h1" />;
}
export function SectionHeader(props: HeaderProps) {
  return <Heading {...props} level="h2" />;
}
export function Breadcrumbs({
  items,
}: {
  items: { label: string; href?: string }[];
}) {
  return (
    <nav aria-label="Breadcrumb">
      <ol className="flex flex-wrap gap-2">
        {items.map(({ label, href }, i) => (
          <li
            key={label}
            aria-current={i === items.length - 1 ? "page" : undefined}
          >
            {i > 0 && (
              <span aria-hidden className="mr-2">
                /
              </span>
            )}
            {href ? (
              <a href={href} className="text-accent-foreground hover:underline">
                {label}
              </a>
            ) : (
              label
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
export function ResponsiveGrid({ className, ...props }: Block) {
  return (
    <div
      className={cn("grid gap-gutter sm:grid-cols-2 xl:grid-cols-3", className)}
      {...props}
    />
  );
}
export function Card({ className, ...props }: Block) {
  return <div className={cn("panel", className)} {...props} />;
}
export function ContentCard({
  children,
  ...header
}: HeaderProps & { children: ReactNode }) {
  return (
    <Card className="space-y-4">
      <SectionHeader {...header} />
      {children}
    </Card>
  );
}
type MetricProps = {
  label: string;
  value: ReactNode;
  detail?: ReactNode;
  icon?: ReactNode;
};
export function StatCard({ label, value, detail, icon }: MetricProps) {
  return (
    <Card className="space-y-2">
      <div className="flex items-center justify-between text-label-md text-muted-foreground">
        {label}
        {icon && (
          <span className="rounded-control p-1.5 bg-accent text-accent-foreground">
            {icon}
          </span>
        )}
      </div>
      <div className="text-headline-lg tabular-nums">{value}</div>
      {detail && (
        <div className="text-body-sm text-muted-foreground">{detail}</div>
      )}
    </Card>
  );
}
export { StatCard as MetricCard };
export function ProgressBar({
  label,
  value,
}: {
  label: string;
  value: number;
}) {
  const percent = Number.isFinite(value)
    ? Math.max(0, Math.min(100, value))
    : 0;
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={percent}
      className="h-2 overflow-hidden rounded-badge bg-secondary"
    >
      <div
        className="h-full bg-accent-foreground"
        style={{ width: percent + "%" }}
      />
    </div>
  );
}
export function DescriptionList({
  items,
}: {
  items: { label: string; value: ReactNode }[];
}) {
  return (
    <dl className="grid grid-cols-2 gap-2">
      {items.map(({ label, value }) => (
        <Fragment key={label}>
          <dt className="text-muted-foreground">{label}</dt>
          <dd className="text-right tabular-nums">{value}</dd>
        </Fragment>
      ))}
    </dl>
  );
}
export function ChartContainer({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <figure className="min-w-0 space-y-3">
      <figcaption className="text-title-lg">{title}</figcaption>
      {children}
    </figure>
  );
}
