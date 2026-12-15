/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        charcoal: {
          950: "#111315",
          900: "#181A1F",
          800: "#242830",
          700: "#343942",
        },
        offwhite: {
          50: "#FDFCFB",
          100: "#F7F6F3",
          200: "#ECEAE4",
        },
        coral: {
          50: "#FFF5F0",
          100: "#FFE6D8",
          500: "#EA580C",
          600: "#C2410C",
        },
      },
    },
  },
  plugins: [],
};
