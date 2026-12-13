"use client";
import { BrandLogo } from "@/components/erp/brand";
import { useState } from "react";
import {
  Layers,
  Palette,
  Plus,
  MoreHorizontal,
  Copy,
  Check,
  ArrowUpRight,
} from "lucide-react";
import type { ColumnDef, RowSelectionState } from "@tanstack/react-table";
import {
  Avatar,
  Button,
  IconButton,
  Badge,
  StatusBadge,
  Tooltip,
  Skeleton,
  Spinner,
  Typography,
  Separator,
} from "@/components/ui";
import {
  Input,
  Textarea,
  Select,
  Combobox,
  Checkbox,
  RadioGroup,
  Switch,
  DatePicker,
  DateRangePicker,
  NumberInput,
  CurrencyInput,
  FormField,
  FileUpload,
} from "@/components/forms";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import {
  Dialog,
  Drawer,
  Toast,
  ConfirmationDialog,
  DropdownMenu,
  Popover,
  Tabs,
  Alert,
  LoadingState,
  EmptyState,
  ErrorState,
} from "@/components/feedback";
import {
  PageContainer,
  PageHeader,
  SectionHeader,
  ResponsiveGrid,
  Card,
  ContentCard,
  MetricCard,
  ProgressBar,
  DescriptionList,
  ChartContainer,
} from "@/components/layout";
import { DataTable } from "@/components/data-table";
import {
  formatCurrency,
  formatDate,
  formatNumber,
  formatPrinterProgress,
} from "@/lib/format";

const examples = [
  "Atlas",
  "Beacon",
  "Cedar",
  "Delta",
  "Elm",
  "Flint",
  "Grove",
  "Harbour",
].map((name, i) => ({
  name,
  status: ["Ready", "Draft", "Review"][i % 3],
  updated: "2026-02-0" + (i + 1),
  count: (i + 1) * 50,
}));
const columns: ColumnDef<(typeof examples)[number]>[] = [
  {
    accessorKey: "name",
    header: "Name",
    cell: ({ row }) => (
      <strong className="text-title-md">{row.original.name}</strong>
    ),
  },
  {
    accessorKey: "status",
    header: "Status",
    filterFn: "equalsString",
    cell: ({ row }) => (
      <StatusBadge
        status={row.original.status}
        tone={
          row.original.status === "Ready"
            ? "success"
            : row.original.status === "Review"
              ? "warning"
              : "neutral"
        }
      />
    ),
  },
  {
    accessorKey: "updated",
    header: "Last updated",
    cell: ({ row }) => formatDate(row.original.updated),
  },
  { accessorKey: "count", header: "Items" },
];
const options = ["Standard", "Compact"].map((value) => ({
  label: value,
  value,
}));
const palette = [
  "primary",
  "accent",
  "muted",
  "border",
  "foreground",
  "info",
  "success",
  "warning",
  "destructive",
];
export default function Showcase() {
  const [name, setName] = useState("");
  const [validate, setValidate] = useState(false);
  const [selection, setSelection] = useState<RowSelectionState>({});
  const [state, setState] = useState("Rows");
  const [retry, setRetry] = useState(false);
  return (
    <PageContainer className="max-w-6xl">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4">
        <BrandLogo />
        <ThemeSwitcher />
      </div>
      <PageHeader
        title="Component library"
        description="Concept A · Premium Enterprise"
        actions={
          <Button onClick={() => Toast.success("Preview saved")}>
            <Check />
            Show notification
          </Button>
        }
      />
      <ResponsiveGrid>
        <MetricCard
          label="Number"
          value={formatNumber(124500)}
          detail="Indian grouping"
          icon={<Layers />}
        />
        <MetricCard
          label="Currency"
          value={formatCurrency("24850.75")}
          detail="Indian rupee"
          icon={<ArrowUpRight />}
        />
        <MetricCard
          label="Progress"
          value={formatPrinterProgress(72)}
          detail={<ProgressBar label="Sample progress" value={72} />}
          icon={<Palette />}
        />
      </ResponsiveGrid>
      <ResponsiveGrid className="xl:grid-cols-2">
        <ContentCard title="Typography">
          <Typography variant="display">Inter</Typography>
          <Typography variant="h3">Section heading</Typography>
          <Typography>Body text for forms, lists and tables.</Typography>
          <Separator />
          <Typography variant="small">
            Regular 400 · Medium 500 · Semibold 600 · Bold 700
          </Typography>
        </ContentCard>
        <ContentCard title="Colour tokens">
          <div className="grid grid-cols-3 gap-3">
            {palette.map((token) => (
              <div key={token} className="space-y-1 text-label-md">
                <div
                  className="rounded-control h-8 border"
                  style={{ backgroundColor: "var(--" + token + ")" }}
                />
                {token}
              </div>
            ))}
          </div>
        </ContentCard>
      </ResponsiveGrid>
      <ContentCard title="Controls and feedback">
        <div className="flex flex-wrap items-center gap-3">
          <Dialog
            title="New example"
            trigger={
              <Button>
                <Plus />
                Open dialog
              </Button>
            }
          >
            <FormField label="Example title">
              {(props) => <Input {...props} />}
            </FormField>
          </Dialog>
          <Drawer
            title="Details"
            trigger={<Button variant="secondary">Open drawer</Button>}
          >
            <DescriptionList
              items={[
                { label: "Name", value: "Atlas" },
                { label: "Status", value: "Ready" },
              ]}
            />
          </Drawer>
          <ConfirmationDialog
            title="Clear selection?"
            trigger={<Button variant="secondary">Clear selection</Button>}
            onConfirm={() => setSelection({})}
          >
            Clear the selected example rows?
          </ConfirmationDialog>
          <Popover
            title="About"
            trigger={<Button variant="ghost">About</Button>}
          >
            Synthetic example data
          </Popover>
          <Button disabled>Disabled</Button>
          <Button loading>Saving</Button>
          <Tooltip content="Duplicate example">
            <IconButton
              label="Duplicate example"
              onClick={() => Toast("Example duplicated")}
            >
              <Copy />
            </IconButton>
          </Tooltip>
          <Avatar name="Example User" />
        </div>
        <div className="flex gap-2 flex-wrap">
          <Badge>Draft</Badge>
          <StatusBadge status="Ready" tone="success" />
          <StatusBadge status="Review" tone="warning" />
          <StatusBadge status="Blocked" tone="error" />
          <StatusBadge status="In progress" tone="info" />
        </div>
      </ContentCard>
      <Card className="space-y-4">
        <SectionHeader
          title="Data table"
          actions={
            <Select
              className="w-auto"
              aria-label="Table state"
              value={state}
              onChange={(e) => setState(e.target.value)}
              options={["Rows", "Loading", "Empty", "Error"].map((value) => ({
                value,
                label: value,
              }))}
            />
          }
        />
        <DataTable
          label="Examples"
          rows={state === "Empty" ? [] : examples}
          columns={columns}
          pageSize={4}
          loading={state === "Loading"}
          error={state === "Error" ? "Unable to load examples" : undefined}
          retry={() => setState("Rows")}
          selection={selection}
          onSelectionChange={setSelection}
          filters={[
            {
              id: "status",
              label: "statuses",
              options: ["Ready", "Draft", "Review"],
            },
          ]}
          getRowId={(row) => row.name}
          actions={(row) => (
            <DropdownMenu
              trigger={
                <IconButton label={"Actions for " + row.name}>
                  <MoreHorizontal />
                </IconButton>
              }
              items={[
                {
                  label: "View details",
                  onSelect: () => Toast(row.name + " · " + row.status),
                },
              ]}
            />
          )}
        />
        <Typography variant="small">
          {Object.keys(selection).length} selected
        </Typography>
      </Card>
      <ContentCard title="Form controls">
        <form
          noValidate
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            setValidate(true);
            if (name.trim()) Toast.success("Example validated");
          }}
        >
          <ResponsiveGrid>
            <FormField
              label="Display name"
              error={
                validate && !name.trim() ? "Enter a display name" : undefined
              }
            >
              {(props) => (
                <Input
                  {...props}
                  required
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                />
              )}
            </FormField>
            <FormField label="Density">
              {(props) => <Select {...props} options={options} />}
            </FormField>
            <FormField label="Find an example">
              {(props) => (
                <Combobox
                  {...props}
                  options={examples.map((row) => row.name)}
                />
              )}
            </FormField>
            <FormField label="Count">
              {(props) => <NumberInput {...props} min={0} />}
            </FormField>
            <FormField label="Amount (INR)">
              {(props) => <CurrencyInput {...props} />}
            </FormField>
            <FormField label="Date">
              {(props) => <DatePicker {...props} />}
            </FormField>
            <DateRangePicker start={{ name: "from" }} end={{ name: "to" }} />
            <FormField label="Sample file">
              {(props) => <FileUpload {...props} />}
            </FormField>
            <FormField label="Notes">
              {(props) => <Textarea {...props} />}
            </FormField>
            <RadioGroup legend="Layout" name="layout" options={options} />
            <label className="flex items-center gap-2 min-h-11">
              <Checkbox />
              Remember selection
            </label>
            <label className="flex items-center gap-2 min-h-11">
              <Switch />
              Show hints
            </label>
          </ResponsiveGrid>
          <Button type="submit">Validate name</Button>
        </form>
      </ContentCard>
      <ContentCard title="Component states">
        <Tabs
          label="Component states"
          items={[
            {
              label: "Loading",
              content: (
                <>
                  <Skeleton />
                  <LoadingState />
                  <Spinner />
                </>
              ),
            },
            { label: "Empty", content: <EmptyState /> },
            {
              label: "Error",
              content: retry ? (
                <Alert>Loaded</Alert>
              ) : (
                <ErrorState
                  message="Preview unavailable"
                  retry={() => setRetry(true)}
                />
              ),
            },
          ]}
        />
        <ChartContainer title="Example completion">
          <ProgressBar label="Completion" value={58} />
        </ChartContainer>
      </ContentCard>
      <div className="grid sm:grid-cols-2">
        <div className="bg-white p-6">
          <BrandLogo background="light" />
        </div>
        <div className="bg-[#162237] p-6">
          <BrandLogo background="dark" />
        </div>
      </div>
    </PageContainer>
  );
}
