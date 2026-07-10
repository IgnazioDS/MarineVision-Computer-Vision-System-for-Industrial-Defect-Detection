import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Backend origin the dev server proxies to. Defaults to the contract port (8001)
// but is overridable via VITE_API_PROXY for local multi-instance setups.
const apiTarget = process.env.VITE_API_PROXY || 'http://localhost:8001';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
      },
      '/healthz': {
        target: apiTarget,
        changeOrigin: true,
      },
    },
  },
});
