/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: '#0a1628',
        matrix: '#00ff00',
        alert: '#ff3b30',
        activeBlue: '#1e90ff'
      },
      boxShadow: {
        glow: '0 0 20px rgba(0,255,0,0.4)'
      },
      backgroundImage: {
        crt: 'linear-gradient(rgba(255,255,255,0.03) 50%, transparent 50%)'
      }
    }
  },
  plugins: []
};

