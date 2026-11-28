import { resolve } from 'node:path';

import { defineConfig } from 'vite';

import { handleApi } from './server/api.js';

const entry = (name) => resolve(import.meta.dirname, name);

export default defineConfig({
  server: {
    host: '0.0.0.0',
    port: 5173,
  },
  build: {
    rollupOptions: {
      input: {
        theater: entry('index.html'),
        console: entry('console.html'),
        quote: entry('quote.html'),
      },
    },
  },
  plugins: [
    {
      name: 'lokal-scent-theater-api',
      configureServer(server) {
        server.middlewares.use(async (req, res, next) => {
          try {
            const url = new URL(req.url ?? '/', 'http://localhost');
            const handled = await handleApi(req, res, url);
            if (!handled) next();
          } catch (error) {
            next(error);
          }
        });
      },
    },
  ],
});
