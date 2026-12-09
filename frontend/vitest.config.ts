import { defineConfig, mergeConfig } from 'vitest/config'

import viteConfig from './vite.config.ts'

// Unit tests for components and lib (P1-T10, decision A-26). happy-dom gives
// components a light DOM; nothing here reaches a real server.
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: 'happy-dom',
      include: ['src/**/*.test.ts'],
      // Page tests mount whole pages; on a busy machine (scripts/check runs
      // many files at once) some need more than the default 5 seconds.
      testTimeout: 15_000,
    },
  }),
)
