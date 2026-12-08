const STORAGE_KEY = 'pos_api_key'

const listeners = new Set()

// La clave vive solo en sessionStorage (se borra al cerrar la pestaña); nunca localStorage ni cookies.
export const getKey = () => sessionStorage.getItem(STORAGE_KEY)
export const setKey = (key) => sessionStorage.setItem(STORAGE_KEY, key)
export const clearKey = () => sessionStorage.removeItem(STORAGE_KEY)

export function onUnauthorized(listener) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function notifyUnauthorized() {
  clearKey()
  listeners.forEach((listener) => listener())
}
