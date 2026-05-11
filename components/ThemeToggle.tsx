export function ThemeToggle({
  enabled,
  onToggle,
}: {
  enabled: boolean;
  onToggle: () => void;
}) {
  return (
    <button
      type="button"
      aria-pressed={enabled}
      onClick={onToggle}
      className="control h-9 px-3"
      title="切换浅色/深色模式"
    >
      {enabled ? "深色" : "浅色"}
    </button>
  );
}
