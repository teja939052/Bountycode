import path from "path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { visualizer } from "rollup-plugin-visualizer";

export default defineConfig({
  plugins: [
    react(),
    visualizer({
      // The local verification gate redirects generated reports outside the checkout.
      filename: process.env.BOUNTYOPS_BUNDLE_REPORT || "bundle-report.html",
      open: false,
      gzipSize: true,
      brotliSize: true,
    }),
  ],
  resolve: {
    dedupe: ["react", "react-dom"],
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },
  optimizeDeps: {
    include: ["react", "react-dom", "react-router-dom", "zustand", "framer-motion", "lucide-react"],
  },
  server: {
    port: 5173,
    host: true,
    strictPort: true,
    allowedHosts: true,
    warmup: {
      clientFiles: ["./src/App.tsx", "./src/main.tsx", "./src/pages/lazy.ts", "./src/components/Navbar.tsx"],
    },
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        ws: true,
      },
      "/ws": {
        target: "ws://127.0.0.1:8000",
        ws: true,
        changeOrigin: true,
      },
    },
  },
  build: {
    target: "es2020",
    cssMinify: "esbuild",
    rollupOptions: {
      output: {
        manualChunks(id) {
          const normalized = id.replace(/\\/g, "/");

          if (!normalized.includes("/node_modules/")) {
            return;
          }

          const pkg = normalized.split("/node_modules/").pop();

          if (/^(react|react-dom|react-router|react-router-dom|zustand|scheduler)\//.test(pkg)) {
            return "react-vendor";
          }

          if (/^(framer-motion|motion-dom|motion-utils)\//.test(pkg)) {
            return "framer-motion";
          }

          if (/^(@monaco-editor\/react|monaco-editor|@monaco-editor\/loader)\//.test(pkg)) {
            return "monaco-editor";
          }
        },
      },
    },
    assetsInlineLimit: 4096,
    assetsInclude: ["**/*.webp", "**/*.svg"],
  },
});
