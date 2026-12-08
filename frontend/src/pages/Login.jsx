import { useState } from 'react'
import { ApiError, validateKey } from '../api/client'
import { setKey } from '../api/session'
import styles from './Login.module.css'

export default function Login({ onSuccess }) {
  const [value, setValue] = useState('')
  const [error, setError] = useState(null)
  const [checking, setChecking] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (checking) return
    const key = value.trim()
    if (!key) {
      setError('Escribe la clave para entrar.')
      return
    }
    setChecking(true)
    setError(null)
    try {
      await validateKey(key)
      setKey(key)
      onSuccess()
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError('Clave incorrecta')
        setValue('')
      } else {
        setError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado. Intenta de nuevo.')
      }
      setChecking(false)
    }
  }

  return (
    <div className={styles.page}>
      <form className={styles.card} onSubmit={handleSubmit}>
        <h1 className={styles.title}>Mi Tienda POS</h1>
        <label className={styles.label} htmlFor="admin-key">
          Clave de administrador
        </label>
        <input
          id="admin-key"
          type="password"
          autoComplete="current-password"
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
        {error && (
          <p className={styles.error} role="alert">
            {error}
          </p>
        )}
        <button type="submit" disabled={checking}>
          {checking ? 'Verificando...' : 'Entrar'}
        </button>
      </form>
    </div>
  )
}
