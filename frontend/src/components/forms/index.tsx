"use client";
import { useId, type ComponentProps, type ReactNode } from "react";
import { Switch as Toggle } from "radix-ui";
import { cn } from "@/lib/utils";

type InputProps = ComponentProps<"input">;
type Option = { label: string; value: string; disabled?: boolean };
export function Input({ className, ...props }: InputProps) {
  return <input className={cn("control", className)} {...props} />;
}
export function Textarea({ className, ...props }: ComponentProps<"textarea">) {
  return <textarea className={cn("control py-2", className)} {...props} />;
}
export function Select({
  options,
  className,
  ...props
}: ComponentProps<"select"> & { options: Option[] }) {
  return (
    <select className={cn("control", className)} {...props}>
      {options.map((o) => (
        <option key={o.value} value={o.value} disabled={o.disabled}>
          {o.label}
        </option>
      ))}
    </select>
  );
}
export function Combobox({
  options,
  ...props
}: InputProps & { options: string[] }) {
  const id = useId();
  return (
    <>
      <Input {...props} list={id} />
      <datalist id={id}>
        {options.map((v) => (
          <option value={v} key={v} />
        ))}
      </datalist>
    </>
  );
}
export function Checkbox({ className, ...props }: InputProps) {
  return (
    <input
      {...props}
      type="checkbox"
      className={cn("size-5 accent-primary", className)}
    />
  );
}
export function Switch(props: ComponentProps<typeof Toggle.Root>) {
  return (
    <Toggle.Root
      type="button"
      {...props}
      className={cn(
        "inline-flex h-6 w-11 items-center rounded-full bg-input p-1 data-[state=checked]:bg-primary",
        props.className,
      )}
    >
      <Toggle.Thumb className="size-4 rounded-full bg-primary-foreground transition-transform data-[state=checked]:translate-x-5" />
    </Toggle.Root>
  );
}
export function RadioGroup({
  legend,
  options,
  ...props
}: Omit<InputProps, "value" | "defaultValue"> & {
  legend: string;
  name: string;
  options: Option[];
  value?: string;
}) {
  const { value, ...rest } = props;
  return (
    <fieldset>
      <legend className="text-label-lg">{legend}</legend>
      <div className="flex flex-wrap gap-4">
        {options.map((o) => (
          <label key={o.value} className="flex items-center gap-2 min-h-11">
            <input
              {...rest}
              type="radio"
              className="size-5 accent-primary"
              value={o.value}
              checked={value === undefined ? undefined : value === o.value}
              disabled={props.disabled || o.disabled}
            />
            {o.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
export function DatePicker(props: InputProps) {
  return <Input {...props} type="date" />;
}
export function DateRangePicker({
  start,
  end,
  legend = "Date range",
}: {
  start: InputProps;
  end: InputProps;
  legend?: string;
}) {
  return (
    <fieldset className="min-w-0">
      <legend className="text-label-lg">{legend}</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        <label>
          From
          <DatePicker {...start} />
        </label>
        <label>
          To
          <DatePicker min={start.value?.toString()} {...end} />
        </label>
      </div>
    </fieldset>
  );
}
export function NumberInput(props: InputProps) {
  return <Input {...props} type="number" />;
}
export function CurrencyInput(props: InputProps) {
  return (
    <div className="relative">
      <span aria-hidden className="absolute left-3 top-1/2 -translate-y-1/2">
        ₹
      </span>
      <Input
        inputMode="decimal"
        pattern="[0-9]+([.][0-9]+)?"
        {...props}
        type="text"
        className={cn("pl-8", props.className)}
      />
    </div>
  );
}
export function SearchInput(props: InputProps) {
  return <Input {...props} type="search" />;
}
export function FileUpload(props: Omit<InputProps, "value" | "defaultValue">) {
  return (
    <Input
      {...props}
      type="file"
      className={cn(
        "py-2 file:mr-3 file:text-accent-foreground file:font-semibold",
        props.className,
      )}
    />
  );
}
export function FormLabel(props: ComponentProps<"label">) {
  return <label {...props} className={cn("text-label-lg", props.className)} />;
}
export function FormError({
  id,
  children,
}: {
  id?: string;
  children: ReactNode;
}) {
  return (
    <p id={id} role="alert" className="text-body-sm text-destructive">
      {children}
    </p>
  );
}
export function FormField({
  label,
  error,
  children,
}: {
  label: string;
  error?: string;
  children: (props: {
    id: string;
    "aria-invalid": boolean;
    "aria-describedby"?: string;
  }) => ReactNode;
}) {
  const id = useId();
  return (
    <div className="grid min-w-0 gap-1 content-start">
      <FormLabel htmlFor={id}>{label}</FormLabel>
      {children({
        id,
        "aria-invalid": !!error,
        "aria-describedby": error ? id + "-error" : undefined,
      })}
      {error && <FormError id={id + "-error"}>{error}</FormError>}
    </div>
  );
}
