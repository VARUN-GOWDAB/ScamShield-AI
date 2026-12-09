import { fileURLToPath } from 'node:url'
import { defineConfig, loadEnv, type Plugin, type ProxyOptions } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const apiRoute = '^/api(?:/|\\?|$)'
const healthRoute = '^/health(?:/|\\?|$)'
const proxiedPath = new RegExp(apiRoute + '|' + healthRoute)

const localApiGuard: Plugin = {
  name: 'scamshield-local-api',
  configureServer(server) {
    server.middlewares.use((request, response, next) => {
      const site = request.headers['sec-fetch-site']
      const origin = request.headers.origin
      const crossOrigin = (site && site !== 'same-origin' && site !== 'none')
        || (origin && origin !== 'http://' + request.headers.host)
      if (proxiedPath.test(request.url || '') && crossOrigin) {
        response.writeHead(403, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
        response.end(JSON.stringify({ detail: 'Use the API from the local workspace origin.' }))
        return
      }
      next()
    })
  },
}

export default defineConfig(({ command, mode, isPreview }) => {
  const web = fileURLToPath(new URL('.', import.meta.url))
  const root = fileURLToPath(new URL('..', import.meta.url))
  const proxy: Record<string, ProxyOptions> = {}

  if (command === 'serve' && !isPreview) {
    const settings = loadEnv(mode, web, 'SCAMSHIELD_DEV_API_URL')
    const { SCAMSHIELD_API_KEY } = loadEnv(mode, root, 'SCAMSHIELD_API_KEY')
    const target = new URL(settings.SCAMSHIELD_DEV_API_URL || 'http://127.0.0.1:8000')
    if (target.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(target.hostname)
      || target.username || target.password || target.pathname !== '/' || target.search || target.hash) {
      throw new Error('SCAMSHIELD_DEV_API_URL must be a loopback HTTP origin.')
    }

    const upstream = (attachKey: boolean): ProxyOptions => ({
      target: target.origin,
      changeOrigin: true,
      configure(server) {
        server.on('proxyReq', proxyRequest => {
          proxyRequest.removeHeader('X-API-Key')
          if (attachKey && SCAMSHIELD_API_KEY?.trim()) {
            proxyRequest.setHeader('X-API-Key', SCAMSHIELD_API_KEY.trim())
          }
        })
        server.on('error', (_error, _request, response) => {
          if (response && 'writeHead' in response && !response.headersSent) {
            response.writeHead(503, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
            response.end(JSON.stringify({ detail: { code: 'BACKEND_OFFLINE', message: 'The backend is unreachable. Start the API and try again.' } }))
          }
        })
      },
    })
    proxy[apiRoute] = upstream(true)
    proxy[healthRoute] = upstream(false)
  }

  return {
    plugins: [react(), tailwindcss(), localApiGuard],
    server: { host: 'localhost', port: 5173, strictPort: true, cors: false, proxy },
    preview: { host: 'localhost', cors: false, proxy: {} },
  }
})
