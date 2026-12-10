import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig, type Plugin } from 'vite'

// Node's process, typed here so the config needs no @types/node.
declare const process: { env: Record<string, string | undefined> }

// Behind Caddy (compose.dev.yaml) the browser reaches Vite on 443, so hot
// reload must connect there; a plain `npm run dev` leaves it unset.
const hmrClientPort = Number(process.env.VITE_HMR_CLIENT_PORT) || undefined

// vuedraggable 4.1.0 ships a webpack bundle whose global-object shim runs
// `new Function("return this")()`. The Production CSP has no 'unsafe-eval',
// so the browser blocks it and reports a violation on every board load (the
// shim then falls back to window, so nothing breaks). Using globalThis gives
// the same object without eval (P9-T02, F-03, A-49). The build fails if the
// text is no longer there, so an upgrade cannot bring the call back unseen.
const DRAGGABLE_EVAL = 'new Function("return this")()'
function draggableWithoutEval(): Plugin {
  return {
    name: 'barg:draggable-without-eval',
    enforce: 'pre',
    transform(code, id) {
      if (!/[\\/]vuedraggable[\\/]dist[\\/]/.test(id)) return null
      if (!code.includes(DRAGGABLE_EVAL)) {
        this.error(`vuedraggable no longer contains ${DRAGGABLE_EVAL}; check this plugin (A-49)`)
      }
      return { code: code.replaceAll(DRAGGABLE_EVAL, 'globalThis'), map: null }
    },
  }
}

export default defineConfig({
  plugins: [draggableWithoutEval(), vue(), tailwindcss()],
  // The dev server pre-bundles dependencies without the plugins above, so
  // the same fix runs there too (the Development CSP has no 'unsafe-eval').
  optimizeDeps: { rolldownOptions: { plugins: [draggableWithoutEval()] } },
  server: {
    hmr: hmrClientPort ? { clientPort: hmrClientPort } : undefined,
  },
})
