/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class', // Enable dark mode with class strategy
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f5f7ff',
          100: '#ebedfe',
          200: '#d4dafd',
          300: '#b4bcfb',
          400: '#9099f7',
          500: '#667eea', // Main brand color
          600: '#5568d3',
          700: '#4553b8',
          800: '#364099',
          900: '#2d367d',
        },
        secondary: {
          50: '#faf5ff',
          100: '#f3e8ff',
          200: '#e9d5ff',
          300: '#d8b4fe',
          400: '#c084fc',
          500: '#764ba2', // Secondary brand color
          600: '#6b3d94',
          700: '#5e3280',
          800: '#4e2a6a',
          900: '#3f2156',
        },
        accent: {
          blue: '#3b82f6',
          red: '#ef4444',
          green: '#10b981',
          yellow: '#f59e0b',
          purple: '#8b5cf6',
        },
        ambulance: {
          idle: '#90CAF9',       // Blue - at base
          dispatched: '#FFD54F', // Yellow - en route
          scene: '#81C784',      // Green - at scene
          transport: '#E57373',  // Red - transporting
          hospital: '#BA68C8',   // Purple - at hospital
          returning: '#B0BEC5',  // Gray - returning
        },
      },
      backgroundImage: {
        'gradient-primary': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        'gradient-card': 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
        'gradient-success': 'linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%)',
        'gradient-warning': 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
        'gradient-info': 'linear-gradient(135deg, #30cfd0 0%, #330867 100%)',
        'gradient-progress': 'linear-gradient(90deg, #4CAF50 0%, #8BC34A 100%)',
      },
      boxShadow: {
        'soft': '0 2px 8px rgba(0, 0, 0, 0.1)',
        'medium': '0 4px 12px rgba(0, 0, 0, 0.15)',
        'strong': '0 8px 24px rgba(0, 0, 0, 0.2)',
        'primary': '0 2px 8px rgba(102, 126, 234, 0.3)',
        'primary-lg': '0 4px 12px rgba(102, 126, 234, 0.4)',
      },
      keyframes: {
        pulse: {
          '0%, 100%': { transform: 'scale(1)' },
          '50%': { transform: 'scale(1.2)' },
        },
        blink: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.5' },
        },
        'idle-pulse': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.7' },
        },
        'move-indicator': {
          '0%, 100%': { boxShadow: '0 2px 8px rgba(255, 213, 79, 0.4)' },
          '50%': { boxShadow: '0 2px 16px rgba(255, 213, 79, 0.8)' },
        },
        'urgent-pulse': {
          '0%, 100%': { boxShadow: '0 2px 8px rgba(229, 115, 115, 0.4)' },
          '50%': { boxShadow: '0 2px 16px rgba(229, 115, 115, 0.8)' },
        },
      },
      animation: {
        'pulse': 'pulse 0.6s ease-out',
        'blink': 'blink 2s infinite',
        'idle-pulse': 'idle-pulse 3s infinite',
        'move-indicator': 'move-indicator 1s infinite',
        'urgent-pulse': 'urgent-pulse 0.8s infinite',
      },
    },
  },
  plugins: [],
}
