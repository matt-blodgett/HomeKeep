import { fileURLToPath, URL } from 'node:url'

import { quasar, transformAssetUrls } from '@quasar/vite-plugin'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig(({ command, mode }) => {
  if (command === 'serve') {
    console.log('Running in development mode, command=%s, mode=%s', command, mode)
  } else {
    console.log('Running in production mode, command=%s, mode=%s', command, mode)
  }
  return {
    plugins: [
      vue({
        template: { transformAssetUrls }
      }),
      quasar({
        sassVariables: fileURLToPath(new URL('./src/css/quasar.variables.sass', import.meta.url))
      })
    ],
    server: {
      proxy: {
        '/api': process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000',
      },
      host: true, // Listens on all addresses (0.0.0.0) so Docker can forward the port
      port: 5173,
      watch: {
        usePolling: true,
      },
    },
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
  }
})
