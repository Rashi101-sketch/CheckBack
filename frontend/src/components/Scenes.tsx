import { cx } from "../lib/format";

/** Arthur's home and the phone tower: the customer's world, drawn from live state. */
export function HomeScene({ network, pendant }: { network: "up" | "down"; pendant: "ok" | "offline" | "checking" | "restarting" }) {
  const pendantColour = { ok: "#10B981", offline: "#94A3B8", checking: "#3B82F6", restarting: "#F59E0B" }[pendant];
  const up = network === "up";
  return (
    <svg viewBox="0 0 360 190" className="h-auto w-full" role="img" aria-label={`Arthur's home. Network ${network}. Pendant ${pendant}.`}>
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" className="[stop-color:#E0F2FE] dark:[stop-color:#0B1A2B]" />
          <stop offset="1" className="[stop-color:#F7F7F4] dark:[stop-color:#070F18]" />
        </linearGradient>
      </defs>
      <rect width="360" height="190" rx="16" fill="url(#sky)" />
      <rect y="160" width="360" height="30" className="fill-emerald-100 dark:fill-emerald-950/60" />
      {/* tower */}
      <g transform="translate(292 40)">
        <path d="M0 120 L14 0 L28 120 M5 80 L23 80 M8 50 L20 50" fill="none" strokeWidth="3" className="stroke-slate-400 dark:stroke-slate-500" strokeLinecap="round" />
        {[14, 24, 34].map((r, i) => (
          <path key={r} d={`M${14 - r} ${-2 + i} A${r} ${r} 0 0 1 ${14 + r} ${-2 + i}`} fill="none" strokeWidth="3" strokeLinecap="round" stroke={up ? "#10B981" : "#CBD5E1"} opacity={up ? 1 - i * 0.25 : 0.6} />
        ))}
        {!up && <path d="M2 -12 L26 12 M26 -12 L2 12" stroke="#DC2626" strokeWidth="4" strokeLinecap="round" />}
      </g>
      {/* house */}
      <g transform="translate(70 62)">
        <path d="M-10 46 L70 -8 L150 46 Z" className="fill-rose-200 dark:fill-rose-900/60" />
        <rect x="0" y="44" width="140" height="56" rx="4" className="fill-white dark:fill-slate-800" />
        <rect x="18" y="58" width="44" height="30" rx="3" className={up || pendant === "ok" ? "fill-amber-200 dark:fill-amber-400/50" : "fill-slate-200 dark:fill-slate-700"} />
        <rect x="88" y="62" width="26" height="38" rx="3" className="fill-emerald-700/70 dark:fill-emerald-800" />
        {/* Arthur in the window, with his pendant */}
        <circle cx="40" cy="66" r="5.5" className="fill-amber-700/80 dark:fill-amber-200/80" />
        <path d="M31 88 Q40 72 49 88 Z" className="fill-sky-700/80 dark:fill-sky-300/70" />
        <circle cx="40" cy="78" r="3.2" fill={pendantColour} />
        {pendant !== "offline" && <circle cx="40" cy="78" r="6.5" fill="none" stroke={pendantColour} strokeWidth="1.5" opacity=".6" />}
      </g>
    </svg>
  );
}

/** Ken, out in the city: the network says he isn't in the Footscray outage. */
export function CityScene({ found }: { found: boolean }) {
  return (
    <svg viewBox="0 0 360 190" className="h-auto w-full" role="img" aria-label="Ken in the city">
      <rect width="360" height="190" rx="16" className="fill-slate-100 dark:fill-slate-900" />
      {[[20, 70, 40], [66, 40, 34], [106, 86, 46], [158, 30, 38], [202, 60, 44], [252, 46, 36], [294, 78, 48]].map(([x, y, w]) => (
        <rect key={x} x={x} y={y} width={w} height={160 - y} rx="3" className="fill-slate-300 dark:fill-slate-700" />
      ))}
      <rect y="160" width="360" height="30" className="fill-slate-200 dark:fill-slate-800" />
      {found && <circle cx="186" cy="128" r="46" fill="#DC2626" fillOpacity=".1" stroke="#DC2626" strokeDasharray="5 5" strokeWidth="2" />}
      <circle cx="186" cy="118" r="7" className="fill-amber-700/80 dark:fill-amber-200/80" />
      <path d="M174 152 Q186 126 198 152 Z" className="fill-indigo-700/80 dark:fill-indigo-300/70" />
      <circle cx="186" cy="136" r="3.4" fill="#94A3B8" />
    </svg>
  );
}

export function StatusDot({ tone, label }: { tone: "ok" | "bad" | "warn" | "info"; label: string }) {
  const cls = { ok: "bg-protected-soft text-protected-ink", bad: "bg-urgent-soft text-urgent-ink", warn: "bg-person-soft text-person-ink", info: "bg-checking-soft text-checking-ink" }[tone];
  const dot = { ok: "bg-protected", bad: "bg-urgent", warn: "bg-person", info: "bg-checking" }[tone];
  return (
    <span className={cx("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] font-semibold", cls)}>
      <span className={cx("h-1.5 w-1.5 rounded-full", dot)} /> {label}
    </span>
  );
}
