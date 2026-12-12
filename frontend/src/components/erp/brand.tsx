import { Layers } from "lucide-react";
export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex gap-3 items-center">
      <span className="inline-flex size-8 items-center justify-center rounded-control bg-primary text-primary-foreground">
        <Layers />
      </span>
      {!compact && <span className="text-title-lg">PrintingWorld</span>}
    </div>
  );
}
