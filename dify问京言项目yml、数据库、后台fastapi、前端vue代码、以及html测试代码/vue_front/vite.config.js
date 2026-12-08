import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

// 默认直连 Dify（http://localhost）与商品后端（http://127.0.0.1:8000）：
// 两者都已放开 CORS，无需代理即可访问。
// 若需要走同源代理（例如 Dify 被防火墙限制、或部署在 https 下），
// 把 .env 中的 VITE_DIFY_TARGET / VITE_SHOP_TARGET 填上，页面里将「服务地址」
// 改写成 /dify-api 与 /shop-api 即可。
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      host: true,
      port: 5173,
      open: false,
      proxy: {
        '/dify-api': {
          target: env.VITE_DIFY_TARGET || 'http://localhost',
          changeOrigin: true,
          rewrite: (p) => p.replace(/^\/dify-api/, ''),
        },
        '/shop-api': {
          target: env.VITE_SHOP_TARGET || 'http://127.0.0.1:8000',
          changeOrigin: true,
          rewrite: (p) => p.replace(/^\/shop-api/, ''),
        },
      },
    },
    build: {
      outDir: 'dist',
      chunkSizeWarningLimit: 900,
    },
  }
})
