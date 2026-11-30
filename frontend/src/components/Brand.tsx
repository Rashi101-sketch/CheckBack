export function LogoMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#0B1B2B" />
      <path d="M9 16.5l4.5 4.5L23 11.5" fill="none" stroke="#10B981" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Brand({ dark = true }: { dark?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <LogoMark />
      <div className="leading-none">
        <div className={`text-[17px] font-semibold tracking-tight ${dark ? "text-white" : "text-ink"}`}>CheckBack</div>
        <div className={`text-[11px] ${dark ? "text-slate-400" : "text-slate-500"}`}>Outage recovery for personal alarms</div>
      </div>
    </div>
  );
}
