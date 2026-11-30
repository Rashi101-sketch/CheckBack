import { Moon, Sun } from "lucide-react";
import { useId } from "react";
import { useTheme } from "../lib/theme";

/** CheckBack mark: a "C" drawn as a fading signal arc, closed by a check. The signal comes back; the alarm is checked. */
export function LogoMark({ size = 32 }: { size?: number }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true">
      <defs>
        <linearGradient id={`cb${id}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#34D399" />
          <stop offset="1" stopColor="#0F766E" />
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="12" fill={`url(#cb${id})`} />
      <path d="M29 12.6 A11 11 0 1 0 29 27.4" fill="none" stroke="#fff" strokeWidth="3.2" strokeLinecap="round" opacity=".5" />
      <path d="M13.6 20.6 L18.2 25.1 L27.6 14.6" fill="none" stroke="#fff" strokeWidth="3.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Brand({ sub = true, onDark = false }: { sub?: boolean; onDark?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <LogoMark />
      <div className="leading-none">
        <div className={`text-[17px] font-semibold tracking-tight ${onDark ? "text-white" : "text-ink dark:text-white"}`}>
          Check<span className="text-brand-dark">Back</span>
        </div>
        {sub && (
          <div className={`mt-0.5 text-[11px] ${onDark ? "text-slate-400" : "text-slate-500 dark:text-slate-400"}`}>
            Outage recovery for personal alarms
          </div>
        )}
      </div>
    </div>
  );
}

export function ThemeToggle({ className = "" }: { className?: string }) {
  const [theme, toggle] = useTheme();
  return (
    <button
      onClick={toggle}
      aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
      title={theme === "dark" ? "Light mode" : "Dark mode"}
      className={`grid h-9 w-9 place-items-center rounded-full text-slate-600 ring-1 ring-slate-200 transition hover:bg-slate-100 dark:text-slate-300 dark:ring-white/15 dark:hover:bg-white/10 ${className}`}
    >
      {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}
