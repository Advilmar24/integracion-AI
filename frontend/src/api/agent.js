import { AGENT_URL, ApiError } from './client'
import { getKey, notifyUnauthorized } from './session'

export const CHAT_TIMEOUT_MS = 30000
export const JARVIS_UNAVAILABLE = 'Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad.'

// POST {AGENT_URL}/chat → { answer, tools_used }. Lanza ApiError con mensaje en español.
export async function askJarvis(question) {
  if (!AGENT_URL) throw new ApiError(0, JARVIS_UNAVAILABLE)

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), CHAT_TIMEOUT_MS)
  let response
  try {
    response = await fetch(`${AGENT_URL}/chat`, {
      method: 'POST',
      headers: {
        'X-API-Key': getKey() ?? '',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ question }),
      signal: controller.signal,
    })
  } catch {
    throw new ApiError(0, JARVIS_UNAVAILABLE)
  } finally {
    clearTimeout(timer)
  }

  if (response.ok) return await response.json()

  let detail
  try {
    detail = (await response.json())?.detail
  } catch {
    detail = undefined
  }
  if (response.status === 401) {
    notifyUnauthorized()
    throw new ApiError(401, typeof detail === 'string' ? detail : 'Falta la clave o es incorrecta')
  }
  if (response.status === 422) {
    throw new ApiError(
      422,
      typeof detail === 'string' ? detail : 'Pregunta inválida: escribe entre 1 y 300 caracteres',
    )
  }
  throw new ApiError(response.status, JARVIS_UNAVAILABLE)
}
