import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Builds into the Django app's static files under fixed names, which base.html loads
// with {% static %}. collectstatic's manifest storage adds the hashes in production.
export default defineConfig({
  plugins: [react()],
  // CSS refers to its fonts relative to itself, wherever STATIC_URL puts it
  base: './',
  build: {
    outDir: '../mailadmin/static/mailadmin/dist',
    emptyOutDir: true,
    sourcemap: true,
    rollupOptions: {
      input: 'src/main.jsx',
      output: {
        entryFileNames: 'main.js',
        assetFileNames: (asset) =>
          asset.names.some((name) => name.endsWith('.css')) ? 'main.css' : 'assets/[name]-[hash][extname]'
      }
    }
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['src/test/setup.js']
  }
});
