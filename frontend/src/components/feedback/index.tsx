"use client";
import { useState, type ReactElement, type ReactNode } from "react";
import {
  Dialog as Modal,
  DropdownMenu as Menu,
  Popover as Pop,
  Tabs as Tab,
} from "radix-ui";
import { X } from "lucide-react";
import { toast } from "sonner";
import { Button, IconButton, Spinner, tones, type Tone } from "../ui";
import { cn } from "@/lib/utils";

export { toast as Toast };
export function Alert({
  tone = "info",
  children,
}: {
  tone?: Tone;
  children: ReactNode;
}) {
  return (
    <div
      className={cn("p-3 rounded-control text-body-md", tones[tone])}
      role={tone === "error" ? "alert" : "status"}
    >
      {children}
    </div>
  );
}
export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 p-6">
      <Spinner label={label} />
      <span aria-hidden>{label}</span>
    </div>
  );
}
export function EmptyState({
  message = "No results",
  action,
}: {
  message?: string;
  action?: ReactNode;
}) {
  return (
    <div
      role="status"
      className="p-6 text-center text-muted-foreground space-y-3"
    >
      <p>{message}</p>
      {action}
    </div>
  );
}
export function ErrorState({
  message,
  retry,
}: {
  message: string;
  retry?: () => void;
}) {
  return (
    <Alert tone="error">
      <div className="flex items-center justify-between gap-2">
        {message}
        {retry && (
          <Button
            variant="secondary"
            className="text-foreground"
            onClick={retry}
          >
            Retry
          </Button>
        )}
      </div>
    </Alert>
  );
}
type OverlayProps<Title = string> = {
  trigger: ReactElement;
  title: Title;
  children: ReactNode;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
};
export function Dialog({
  trigger,
  title,
  children,
  open,
  onOpenChange,
  side = false,
}: OverlayProps<string | ReactElement> & { side?: boolean }) {
  return (
    <Modal.Root open={open} onOpenChange={onOpenChange}>
      <Modal.Trigger asChild>{trigger}</Modal.Trigger>
      <Modal.Portal>
        <Modal.Overlay className="fixed inset-0 z-40 bg-black/40" />
        <Modal.Content
          aria-describedby={undefined}
          className={cn(
            "floating fixed w-md max-h-dvh overflow-auto space-y-4 p-6",
            side
              ? "right-0 top-0 h-dvh rounded-none"
              : "top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2",
          )}
        >
          <div className="flex items-center justify-between gap-2">
            <Modal.Title className="text-headline-sm">{title}</Modal.Title>
            <Modal.Close asChild>
              <IconButton label="Close">
                <X />
              </IconButton>
            </Modal.Close>
          </div>
          {children}
        </Modal.Content>
      </Modal.Portal>
    </Modal.Root>
  );
}
export function Sheet(props: OverlayProps<string | ReactElement>) {
  return <Dialog {...props} side />;
}
export { Sheet as Drawer };
export function ConfirmationDialog({
  onConfirm,
  children,
  ...props
}: Omit<OverlayProps, "open" | "onOpenChange"> & { onConfirm: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <Dialog {...props} open={open} onOpenChange={setOpen}>
      {children}
      <div className="flex gap-2 justify-end">
        <Button variant="secondary" onClick={() => setOpen(false)}>
          Cancel
        </Button>
        <Button
          onClick={() => {
            onConfirm();
            setOpen(false);
          }}
        >
          Confirm
        </Button>
      </div>
    </Dialog>
  );
}
export function Popover({ trigger, title, children, ...props }: OverlayProps) {
  return (
    <Pop.Root {...props}>
      <Pop.Trigger asChild>{trigger}</Pop.Trigger>
      <Pop.Portal>
        <Pop.Content
          aria-label={title}
          collisionPadding={12}
          sideOffset={6}
          className="floating"
        >
          {children}
        </Pop.Content>
      </Pop.Portal>
    </Pop.Root>
  );
}
export function DropdownMenu({
  trigger,
  items,
  modal = true,
}: {
  modal?: boolean;
  trigger: ReactElement;
  items: { label: string; onSelect: () => void; disabled?: boolean }[];
}) {
  return (
    <Menu.Root modal={modal}>
      <Menu.Trigger asChild>{trigger}</Menu.Trigger>
      <Menu.Portal>
        <Menu.Content
          onKeyDownCapture={(event) => {
            // Radix consumes Tab. For a non-modal menu, resume native traversal
            // from the trigger instead of trapping focus in the portal.
            if (!modal && event.key === "Tab") {
              event.stopPropagation();
              document.getElementById(event.currentTarget.getAttribute("aria-labelledby") ?? "")?.focus();
            }
          }}
          className="floating min-w-40 p-1"
          collisionPadding={10}
          sideOffset={4}
        >
          {items.map(({ label, ...props }) => (
            <Menu.Item
              {...props}
              key={label}
              className="px-3 flex items-center min-h-11 lg:min-h-9 rounded-control data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground data-[disabled]:opacity-60"
            >
              {label}
            </Menu.Item>
          ))}
        </Menu.Content>
      </Menu.Portal>
    </Menu.Root>
  );
}
export function Tabs({
  label,
  items,
}: {
  label: string;
  items: { label: string; content: ReactNode }[];
}) {
  return (
    <Tab.Root defaultValue={items[0]?.label}>
      <Tab.List className="flex flex-wrap gap-2 border-b" aria-label={label}>
        {items.map((i) => (
          <Tab.Trigger
            key={i.label}
            className="px-2 min-h-11 border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:text-accent-foreground text-label-lg"
            value={i.label}
          >
            {i.label}
          </Tab.Trigger>
        ))}
      </Tab.List>
      {items.map((i) => (
        <Tab.Content className="pt-4" key={i.label} value={i.label}>
          {i.content}
        </Tab.Content>
      ))}
    </Tab.Root>
  );
}
