/// <reference types="vitest" />
import { defineConfig, configDefaults } from "vitest/config";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    css: true,
    include: ["src/**/*.{test,spec}.{js,mjs,cjs,ts,mts,cts,jsx,tsx}"],
    // Native Node test suites run separately via npm run test:node.
    exclude: [...configDefaults.exclude, "src/components/bc2/**/*.test.mjs", "src/utils/learningTimeline.test.mjs", "src/utils/cresnelContext.test.mjs", "src/utils/cresnelVoice.test.mjs", "src/utils/diagnosticPrivacy.test.mjs", "src/utils/codeDraftCache.test.mjs", "src/utils/dryRunModel.test.mjs", "src/utils/pythonTraceHarness.test.mjs", "src/utils/runtimeEvidence.test.mjs", "src/utils/offlineEventQueue.test.mjs", "src/utils/visualClarity.test.mjs"],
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
