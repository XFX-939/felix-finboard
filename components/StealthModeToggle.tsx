export function StealthModeToggle({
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
      title="切换低调模式"
    >
      {enabled ? "低调已开" : "低调模式"}
    </button>
  );
}
