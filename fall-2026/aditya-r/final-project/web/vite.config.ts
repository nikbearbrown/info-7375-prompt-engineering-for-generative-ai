import path from "path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

// DayThread dashboard. Dev server proxies /api to the local FastAPI server (127.0.0.1:8765).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: { host: "127.0.0.1", proxy: { "/api": "http://127.0.0.1:8765" } },
})
