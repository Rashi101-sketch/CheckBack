import { useEffect, useState } from "react";

export type Theme = "light" | "dark";
const KEY = "checkback.theme";

function stored(): Theme {
  try {
    return localStorage.getItem(KEY) === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

/** Apply the saved theme before React renders (light by default). `?theme=dark|light` sets it from a link. */
export function applyStoredTheme(): void {
  const asked = new URLSearchParams(location.search).get("theme");
  if (asked === "dark" || asked === "light") {
    try {
      localStorage.setItem(KEY, asked);
    } catch {
      /* not remembered */
    }
  }
  document.documentElement.classList.toggle("dark", (asked || stored()) === "dark");
}

export function useTheme(): [Theme, () => void] {
  const [theme, setTheme] = useState<Theme>(stored);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    try {
      localStorage.setItem(KEY, theme);
    } catch {
      /* private mode: just not remembered */
    }
  }, [theme]);
  // Keep tabs in sync (e.g. console and story open side by side).
  useEffect(() => {
    const onStorage = (e: StorageEvent) => e.key === KEY && setTheme(stored());
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))];
}
