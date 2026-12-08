import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  base: "/playtest-dist/",
  plugins: [react()],
  build: {
    outDir: "playtest-dist",
    rollupOptions: { input: "lesson-playtest.html" },
  },
});
