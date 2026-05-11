import type { DataStatus } from "@/lib/types";
import { cn } from "@/lib/utils";

const statusText: Record<DataStatus, string> = {
  realtime: "实时",
  cache: "缓存",
  exception: "异常",
};

const statusClass: Record<DataStatus, string> = {
  realtime: "border-fall/20 bg-fall/10 text-fall",
  cache: "border-primary/20 bg-primary/10 text-primary",
  exception: "border-rise/20 bg-rise/10 text-rise",
};

export function StatusBadge({ status }: { status: DataStatus }) {
  return (
    <span
      className={cn(
        "inline-flex h-8 items-center border px-3 text-xs font-medium",
        statusClass[status],
      )}
      style={{ borderRadius: 999 }}
    >
      数据状态：{statusText[status]}
    </span>
  );
}
