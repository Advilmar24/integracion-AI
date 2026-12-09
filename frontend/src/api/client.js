import { getKey, notifyUnauthorized } from './session'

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

export const REQUEST_TIMEOUT_MS = 15000
export const NETWORK_ERROR = 'No se pudo conectar con el sistema. Revisa tu conexión e intenta de nuevo.'

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

// options: { method = 'GET', body, key = getKey(), notify401 = true }
export async function apiFetch(path, options = {}) {
  const { method = 'GET', body, key = getKey(), notify401 = true } = options
  if (!API_URL) throw new ApiError(0, NETWORK_ERROR)

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)
  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers: {
        'X-API-Key': key ?? '',
        ...(body !== undefined && { 'Content-Type': 'application/json' }),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    })
  } catch {
    throw new ApiError(0, NETWORK_ERROR)
  } finally {
    clearTimeout(timer)
  }

  if (response.status === 204) return null
  if (response.ok) return await response.json()

  let detail
  try {
    detail = (await response.json())?.detail
  } catch {
    detail = undefined
  }
  if (response.status === 401 && notify401) notifyUnauthorized()
  const message =
    typeof detail === 'string'
      ? detail
      : response.status === 422
        ? 'Revisa los datos del formulario'
        : `Ocurrió un error inesperado (código ${response.status}). Intenta de nuevo.`
  throw new ApiError(response.status, message)
}

export const validateKey = (key) => apiFetch('/api/summary/today', { key, notify401: false })
export const getSummaryToday = () => apiFetch('/api/summary/today')
export const sendDailySummary = () => apiFetch('/api/notifications/daily-summary', { method: 'POST' })
export const getProducts = () => apiFetch('/api/products')
export const createProduct = (data) => apiFetch('/api/products', { method: 'POST', body: data })
export const updateProduct = (id, data) => apiFetch(`/api/products/${id}`, { method: 'PUT', body: data })
export const deactivateProduct = (id) => apiFetch(`/api/products/${id}`, { method: 'DELETE' })
export const createSale = (payload) => apiFetch('/api/sales', { method: 'POST', body: payload })
