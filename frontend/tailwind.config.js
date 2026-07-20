/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#172033',
        line: '#d7dee8',
        cloud: '#f5f8fb',
        azure: '#0078d4',
        mint: '#0f766e',
        amber: '#b45309',
        rose: '#be123c'
      }
    }
  },
  plugins: []
};
