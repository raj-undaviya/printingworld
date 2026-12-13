import { PeriodProvider } from "@/components/erp/shell";
export const metadata = { title: "PrintingWorld ERP" };

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <PeriodProvider>{children}</PeriodProvider>;
}
