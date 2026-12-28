import { defineConfig } from "vite";

export default defineConfig({
  root: ".",
  base: "/static/dist/",
  publicDir: false,
  build: {
    outDir: "static/dist",
    emptyOutDir: true,
    manifest: true,
    // Nada incrustado como data: la política de seguridad solo admite archivos propios.
    assetsInlineLimit: 0,
    target: "es2022",
    // Three.js pesa más de 500 kB por sí solo; se carga aparte y después de la portada.
    chunkSizeWarningLimit: 800,
    rollupOptions: { input: "frontend/src/main.ts" },
  },
});
