import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// Node's process, typed here so the config needs no @types/node.
declare const process: { env: Record<string, string | undefined> }

// Behind Caddy (compose.dev.yaml) the browser reaches Vite on 443, so hot
// reload must connect there; a plain `npm run dev` leaves it unset.
const hmrClientPort = Number(process.env.VITE_HMR_CLIENT_PORT) || undefined

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    hmr: hmrClientPort ? { clientPort: hmrClientPort } : undefined,
  },
})
