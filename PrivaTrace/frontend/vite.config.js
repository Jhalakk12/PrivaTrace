import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 3000,
    watch: {
       usePolling: true,
    },
    // Serve index.html for all routes so react-router-dom handles them
    historyApiFallback: true,
  },
})
