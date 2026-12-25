import { defineConfig } from "vite";

export default defineConfig({
  base: "./",
  oxc: { jsx: { runtime: "automatic", importSource: "react" } },
  build: { target: "es2022", assetsInlineLimit: 0, chunkSizeWarningLimit: 1400 },
  server: { host: "127.0.0.1", port: 5190, strictPort: true, fs: { allow: [".."] } },
  preview: { host: "127.0.0.1", port: 5191, strictPort: true },
});
