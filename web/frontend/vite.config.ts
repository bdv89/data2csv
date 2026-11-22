import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  base: "/data_to_csv/",
  server: {
    host: '0.0.0.0',
  },
})
