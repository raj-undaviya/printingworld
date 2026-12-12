import { PeriodProvider } from "@/components/erp/shell";
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <PeriodProvider>{children}</PeriodProvider>;
}
