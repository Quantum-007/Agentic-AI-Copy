/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F6F1E8",
        ink: "#1C1915",
        clay: "#C45C26",
        moss: "#3F5C4A",
        rule: "#E4D9C8",
        panel: "#1B1916",
      },
      fontFamily: {
        serif: ["Fraunces", "Georgia", "serif"],
        sans: ["Source Sans 3", "ui-sans-serif", "system-ui"],
        mono: ["IBM Plex Mono", "ui-monospace", "monospace"],
      },
      boxShadow: {
        card: "0 1px 0 rgba(28,25,21,0.04), 0 12px 32px rgba(28,25,21,0.06)",
      },
    },
  },
  plugins: [],
};
