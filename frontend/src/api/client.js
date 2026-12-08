const stripTrailingSlash = (url) => (url || '').replace(/\/+$/, '')

export const API_URL = stripTrailingSlash(import.meta.env.VITE_API_URL)
export const AGENT_URL = stripTrailingSlash(import.meta.env.VITE_AGENT_URL)

const HEALTH_TIMEOUT_MS = 8000

// Devuelve true solo si el servicio responde 200 con {"status":"ok"}; cualquier error es false.
export async function checkHealth(baseUrl) {
  if (!baseUrl) return false
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), HEALTH_TIMEOUT_MS)
  try {
    const response = await fetch(`${baseUrl}/health`, { signal: controller.signal })
    if (response.status !== 200) return false
    const data = await response.json()
    return data?.status === 'ok'
  } catch {
    return false
  } finally {
    clearTimeout(timer)
  }
}
