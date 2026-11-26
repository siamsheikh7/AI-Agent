/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'navy-sidebar': '#101D36',
        'secondary-navy': '#172844',
        'primary-blue': '#2563EB',
        'sky-blue': '#38BDF8',
        'main-background': '#F4F7FC',
        'card-background': '#FFFFFF',
        'main-text': '#0F172A',
        'secondary-text': '#64748B',
        'border-color': '#E2E8F0',
        'success': '#16A34A',
        'warning': '#F59E0B',
        'danger': '#DC2626',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        subtle: '0 4px 6px rgba(0, 0, 0, 0.05), 0 1px 3px rgba(0, 0, 0, 0.03)',
      }
    },
  },
  plugins: [],
}