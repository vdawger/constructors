import { resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import { withAssetVersion } from "./src/assetVersion.ts";

const ASSET_URL_ATTR = /\b(src|href|content|poster|srcset)="([^"]*)"/g;
const ASSET_PATH = /^(?:https?:\/\/[^/]+)?\/(?:media|models)\//;

function assetVersionPlugin(): Plugin {
  return {
    name: "rockingrigs-asset-version",
    transformIndexHtml: {
      order: "post",
      handler(html) {
        return html.replace(ASSET_URL_ATTR, (match, attr: string, value: string) => {
          if (attr === "srcset") {
            const next = value
              .split(",")
              .map((part) => {
                const [url, ...rest] = part.trim().split(/\s+/);
                return [url && ASSET_PATH.test(url) ? withAssetVersion(url) : url, ...rest].join(" ");
              })
              .join(", ");
            return `${attr}="${next}"`;
          }
          return ASSET_PATH.test(value) ? `${attr}="${withAssetVersion(value)}"` : match;
        });
      },
    },
  };
}

export default defineConfig({
  plugins: [assetVersionPlugin()],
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
        support: resolve(import.meta.dirname, "support/index.html"),
      },
    },
  },
  server: { host: "127.0.0.1", port: 5180, strictPort: true },
  preview: { host: "127.0.0.1", port: 5181, strictPort: true },
});
