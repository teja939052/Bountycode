/// <reference types="vitest" />
import { defineConfig, configDefaults } from "vitest/config";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    css: true,
    include: ["src/**/*.{test,spec}.{js,mjs,cjs,ts,mts,cts,jsx,tsx}"],
    // Native node:test suites run through npm run test:node, not jsdom/Vitest.
    exclude: [...configDefaults.exclude,
      "src/components/bc2/content_enrichment_v2/advanced.test.mjs",
      "src/components/bc2/content_enrichment_v2/engines.test.mjs",
      "src/components/bc2/mega_g/discovery.test.mjs",
      "src/components/bc2/mega_h/api.test.mjs",
      "src/components/bc2/tests/atlas.test.mjs",
      "src/components/bc2/tests/byte.test.mjs",
      "src/components/bc2/tests/intelligence.test.mjs",
      "src/components/bc2/tests/labs.test.mjs",
      "src/components/bc2/tests/memory.test.mjs",
      "src/components/bc2/tests/navigation.test.mjs",
      "src/components/bc2/tests/trace.test.mjs",
      "src/components/bc2/ultra_j/model.test.mjs",
    ],
    testTimeout: 10000,
    pool: "threads",
    coverage: {
      reporter: ["text", "json", "html"],
    },
  },
  resolve: {
    dedupe: ["react", "react-dom"],
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
});
