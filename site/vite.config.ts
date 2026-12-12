import { resolve } from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  build: {
    target: "es2022",
    assetsInlineLimit: 0,
    chunkSizeWarningLimit: 800,
    rollupOptions: {
      input: {
        main: resolve(import.meta.dirname, "index.html"),
        build: resolve(import.meta.dirname, "build/index.html"),
        marketplace: resolve(import.meta.dirname, "marketplace/index.html"),
        storeFaq: resolve(import.meta.dirname, "store/faq/index.html"),
        storeSuccess: resolve(import.meta.dirname, "store/success/index.html"),
        storeCancel: resolve(import.meta.dirname, "store/cancel/index.html"),
      },
    },
  },
  server: { host: "127.0.0.1", port: 5180, strictPort: true },
  preview: { host: "127.0.0.1", port: 5181, strictPort: true },
});
