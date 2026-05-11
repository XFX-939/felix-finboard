import type { DataStatus } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";
import { StealthModeToggle } from "@/components/StealthModeToggle";
import { ThemeToggle } from "@/components/ThemeToggle";

export function Header({
  updatedAt,
  dataStatus,
  darkMode,
  stealthMode,
  refreshing,
  onToggleDarkMode,
  onToggleStealthMode,
  onRefresh,
}: {
  updatedAt: string | null;
  dataStatus: DataStatus;
  darkMode: boolean;
  stealthMode: boolean;
  refreshing: boolean;
  onToggleDarkMode: () => void;
  onToggleStealthMode: () => void;
  onRefresh: () => void;
}) {
  return (
    <header className="sticky top-0 z-20 border-b border-borderline bg-surface/90 px-4 py-3 backdrop-blur sm:px-6">
      <div className="mx-auto flex max-w-7xl flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="min-w-0">
          <div className="flex items-baseline gap-3">
            <h1 className="truncate text-lg font-semibold tracking-normal text-slate-900 dark:text-slate-50">
              {stealthMode ? "数据看板" : "Felix FinBoard"}
            </h1>
            <span className="hidden text-xs text-muted sm:inline">
              {stealthMode ? "monitoring panel" : "个人金融行情观察面板"}
            </span>
          </div>
          {!stealthMode && (
            <p className="mt-0.5 text-xs text-muted">
              A quiet financial dashboard for personal tracking.
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="metric text-xs text-muted">
            更新：{updatedAt || "--"}
          </span>
          <StatusBadge status={dataStatus} />
          <button
            type="button"
            onClick={onRefresh}
            disabled={refreshing}
            className="control h-9 px-3 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {refreshing ? "刷新中" : "刷新"}
          </button>
          <ThemeToggle enabled={darkMode} onToggle={onToggleDarkMode} />
          <StealthModeToggle enabled={stealthMode} onToggle={onToggleStealthMode} />
        </div>
      </div>
    </header>
  );
}
