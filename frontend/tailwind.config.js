// tailwind.config.js
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: "class", // enable class based dark mode
  theme: {
    extend: {
      colors: {
        primary: "#E50914", // cinematic red accent
        background: "#0F0F0F",
        surface: "#121212",
        "surface-variant": "#1E1E1E",
        onSurface: "#FFFFFF",
        onBackground: "#CCCCCC",
      },
    },
  },
  plugins: [],
};
