/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ["Space Grotesk", "sans-serif"],
        body: ["Manrope", "sans-serif"],
      },
      colors: {
        ink: "#0b1021",
        mint: "#00d29f",
        coral: "#ff6f61",
        sky: "#1f7ae0",
      },
      boxShadow: {
        glass: "0 10px 40px rgba(0,0,0,0.20)",
      },
    },
  },
  plugins: [],
};
