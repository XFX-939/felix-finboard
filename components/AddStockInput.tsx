"use client";

import { useState } from "react";

export function AddStockInput({
  onAdd,
  disabled,
}: {
  onAdd: (query: string) => Promise<void>;
  disabled: boolean;
}) {
  const [query, setQuery] = useState("");

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = query.trim();
    if (!value) return;
    await onAdd(value);
    setQuery("");
  }

  return (
    <form onSubmit={handleSubmit} className="grid gap-2 sm:grid-cols-[1fr_auto]">
      <input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="输入股票代码或名称，例如 300308 / 中际旭创"
        className="control h-10 w-full px-3 outline-none focus:border-primary"
        disabled={disabled}
      />
      <button
        type="submit"
        disabled={disabled || !query.trim()}
        className="control h-10 px-4 font-medium text-primary disabled:cursor-not-allowed disabled:opacity-60"
      >
        {disabled ? "添加中" : "添加"}
      </button>
    </form>
  );
}
