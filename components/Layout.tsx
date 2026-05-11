"use client";

import type { DataStatus } from "@/lib/types";
import { Disclaimer } from "@/components/Disclaimer";
import { Header } from "@/components/Header";

export function Layout({
  children,
  updatedAt,
  dataStatus,
  darkMode,
  stealthMode,
  refreshing,
  onToggleDarkMode,
  onToggleStealthMode,
  onRefresh,
}: {
  children: React.ReactNode;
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
    <div className="min-h-screen bg-surface text-slate-800 dark:text-slate-100">
      <Header
        updatedAt={updatedAt}
        dataStatus={dataStatus}
        darkMode={darkMode}
        stealthMode={stealthMode}
        refreshing={refreshing}
        onToggleDarkMode={onToggleDarkMode}
        onToggleStealthMode={onToggleStealthMode}
        onRefresh={onRefresh}
      />
      <main className="mx-auto grid max-w-7xl gap-5 px-4 py-5 sm:px-6">{children}</main>
      <Disclaimer />
    </div>
  );
}
