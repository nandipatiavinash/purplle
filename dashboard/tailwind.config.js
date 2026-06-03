/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        purplle: {
          50: '#f9f5ff',
          100: '#f1e6ff',
          200: '#e5ccff',
          500: '#a347ff',
          600: '#8f20fd',
          700: '#7a0ce3',
          900: '#38006b',
        },
      },
    },
  },
  plugins: [],
}
