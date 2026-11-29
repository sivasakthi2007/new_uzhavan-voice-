/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        uzhavan: {
          primary: '#176B45',
          'primary-hover': '#1B6E3C',
          'primary-container': '#D9F2E3',
          'on-primary-container': '#0B3D26',
          leaf: '#4FA66A',
          'leaf-soft': '#E2F4E9',
          bg: '#F8FAF5',
          surface: '#FFFFFF',
          'surface-low': '#F1F5EC',
          'surface-high': '#E2E9DA',
          text: '#17251D',
          muted: '#718078',
          'muted-strong': '#4B5951',
          yellow: '#E7B84B',
          'yellow-soft': '#FFF0D6',
          'yellow-text': '#3D2200',
          danger: '#B32829',
          'danger-soft': '#FFDAD6',
          'danger-text': '#7A1013',
          border: '#CFD8CF',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Tamil', 'system-ui', 'sans-serif'],
        tamil: ['Noto Sans Tamil', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
}
