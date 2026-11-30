/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}", "!./src/legacy/**"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter Variable"', "Inter", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
      },
      colors: {
        ink: { DEFAULT: "#0B1B2B", 2: "#13283D", 3: "#1E3A55" },
        brand: { DEFAULT: "#10B981", dark: "#047857", light: "#D1FAE5" },
        // One colour per status group, used on every screen.
        protected: { DEFAULT: "#059669", soft: "#D1FAE5", ink: "#065F46" },
        checking: { DEFAULT: "#2563EB", soft: "#DBEAFE", ink: "#1E40AF" },
        person: { DEFAULT: "#D97706", soft: "#FEF3C7", ink: "#92400E" },
        urgent: { DEFAULT: "#DC2626", soft: "#FEE2E2", ink: "#991B1B" },
        offline: { DEFAULT: "#64748B", soft: "#E2E8F0", ink: "#334155" },
        hidden: { DEFAULT: "#7C3AED", soft: "#EDE9FE", ink: "#5B21B6" },
      },
      boxShadow: {
        card: "0 1px 2px rgba(11,27,43,.06), 0 4px 16px rgba(11,27,43,.06)",
      },
      keyframes: {
        pulseRing: { "0%": { transform: "scale(.8)", opacity: ".7" }, "100%": { transform: "scale(2.2)", opacity: "0" } },
        slideIn: { "0%": { transform: "translateX(24px)", opacity: "0" }, "100%": { transform: "translateX(0)", opacity: "1" } },
        fadeUp: { "0%": { transform: "translateY(6px)", opacity: "0" }, "100%": { transform: "translateY(0)", opacity: "1" } },
      },
      animation: {
        pulseRing: "pulseRing 1.6s ease-out infinite",
        slideIn: "slideIn .22s ease-out",
        fadeUp: "fadeUp .25s ease-out",
      },
    },
  },
  plugins: [],
};
