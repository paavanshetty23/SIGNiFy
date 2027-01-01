/** @type {import('tailwindcss').Config} */
// Palette from the penguin logo: mint ground, pine feathers, coral hands.
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#0E3B35',
        mint: '#CFEADF',
        mist: '#EEF7F3',
        line: '#C9DED6',
        coral: '#F0563B',
        brick: '#B5321B',
        teal: {
          50: '#EEF7F3', 100: '#DDF1E8', 200: '#B7DDCE', 300: '#8FC8B4', 400: '#5E9A88', 500: '#3A8F78',
          600: '#1F8A73', 700: '#146353', 800: '#0E4A40', 900: '#0E3B35',
        },
        gray: {
          50: '#F5F9F7', 100: '#E9F1EE', 200: '#C9DED6', 300: '#AFC8BF', 400: '#7B988F', 500: '#587369',
          600: '#456158', 700: '#33524A', 800: '#1F4740', 900: '#0E3B35',
        },
        amber: {
          50: '#FFF8DC', 100: '#FFEFB0', 200: '#FFE37F', 300: '#FFDB5C', 400: '#F5C52E', 500: '#D9A514',
          600: '#8F6A00', 700: '#755600', 800: '#5E4500', 900: '#4A3700', 950: '#352700',
        },
        red: {
          50: '#FDECEF', 100: '#FAD5DB', 200: '#F4AEB9', 600: '#C92D47', 700: '#AB2239', 800: '#8C1A2D', 900: '#6E1524',
        },
      },
      fontFamily: {
        sans: ['"Anek Latin"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
