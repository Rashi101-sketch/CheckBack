/** @type {import('tailwindcss').Config} */
const v = (name) => `rgb(var(--${name}) / <alpha-value>)`;

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}", "!./src/legacy/**"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter Variable"', "Inter", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
        display: ['"Instrument Serif"', "Georgia", "serif"],
      },
      colors: {
        ink: { DEFAULT: "#0B1B2B", 2: "#13283D", 3: "#1E3A55" },
        paper: v("paper"), // page background: warm off-white in light, deep navy in dark
        brand: { DEFAULT: "#10B981", dark: v("brand-dark"), light: v("brand-light"), coral: "#F97316" },
        // One colour per status group, used on every screen. "soft" and "ink" switch with the theme.
        protected: { DEFAULT: "#059669", soft: v("protected-soft"), ink: v("protected-ink") },
        checking: { DEFAULT: "#2563EB", soft: v("checking-soft"), ink: v("checking-ink") },
        person: { DEFAULT: "#D97706", soft: v("person-soft"), ink: v("person-ink") },
        urgent: { DEFAULT: "#DC2626", soft: v("urgent-soft"), ink: v("urgent-ink") },
        offline: { DEFAULT: "#64748B", soft: v("offline-soft"), ink: v("offline-ink") },
        hidden: { DEFAULT: "#7C3AED", soft: v("hidden-soft"), ink: v("hidden-ink") },
      },
      boxShadow: {
        card: "0 1px 2px rgba(11,27,43,.05), 0 6px 24px rgba(11,27,43,.06)",
        float: "0 20px 60px -15px rgba(11,27,43,.35)",
      },
      keyframes: {
        pulseRing: { "0%": { transform: "scale(.8)", opacity: ".7" }, "100%": { transform: "scale(2.2)", opacity: "0" } },
        slideIn: { "0%": { transform: "translateX(24px)", opacity: "0" }, "100%": { transform: "translateX(0)", opacity: "1" } },
        fadeUp: { "0%": { transform: "translateY(6px)", opacity: "0" }, "100%": { transform: "translateY(0)", opacity: "1" } },
        rise: { "0%": { transform: "translateY(18px)", opacity: "0" }, "100%": { transform: "translateY(0)", opacity: "1" } },
        float: { "0%,100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-6px)" } },
      },
      animation: {
        pulseRing: "pulseRing 1.6s ease-out infinite",
        slideIn: "slideIn .22s ease-out",
        fadeUp: "fadeUp .25s ease-out",
        rise: "rise .6s cubic-bezier(.2,.8,.2,1) both",
        float: "float 6s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
