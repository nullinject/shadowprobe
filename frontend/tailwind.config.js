/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        panel: "#131924",
        surface: "#1a2230",
        border: "#243244",
        accent: "#34d399",
        accent2: "#22d3ee",
        muted: "#94a3b8",
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(52, 211, 153, 0.14), 0 18px 40px rgba(3, 8, 20, 0.45)",
      },
    },
  },
  plugins: [],
};
