import { useState } from 'react'
import { ApiError, validateKey } from '../api/client'
import { setKey } from '../api/session'
import styles from './Login.module.css'

export default function Login({ onSuccess }) {
  const [value, setValue] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const [checking, setChecking] = useState(false)
  // La entrada escalonada solo la primera vez; en un error la tarjeta solo tiembla
  const enter = attempt === 0 ? "rise" : ""

  function fail(message) {
    setError(message)
    setAttempt((n) => n + 1)
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (checking) return
    const key = value.trim()
    if (!key) {
      fail('Escribe la clave para entrar.')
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
        fail('Clave incorrecta')
        setValue('')
      } else {
        fail(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado. Intenta de nuevo.')
      }
      setChecking(false)
    }
  }

  return (
    <div className={styles.page}>
      <div className={styles.orbit} aria-hidden="true">
        <span />
        <span />
        <span />
      </div>

      <form
        key={attempt}
        className={`${styles.card} glass ${error ? styles.denied : ''}`}
        onSubmit={handleSubmit}
        noValidate
      >
        <span className={`${styles.mark} ${enter}`} aria-hidden="true" />
        <h1 className={`${styles.title} ${enter}`} style={{ '--i': 1 }}>
          Mi Tienda POS
        </h1>
        <p className={`${styles.lead} ${enter}`} style={{ '--i': 2 }}>
          Escribe la clave de administrador para abrir la caja.
        </p>

        <label className={`${styles.label} ${enter}`} style={{ '--i': 3 }} htmlFor="admin-key">
          Clave de administrador
        </label>
        <div className={`${styles.field} ${enter}`} style={{ '--i': 4 }}>
          <input
            id="admin-key"
            type={visible ? 'text' : 'password'}
            autoComplete="current-password"
            autoFocus
            value={value}
            aria-invalid={error ? 'true' : undefined}
            aria-describedby={error ? 'login-error' : undefined}
            onChange={(e) => setValue(e.target.value)}
          />
          <button
            type="button"
            className={styles.reveal}
            aria-pressed={visible}
            onClick={() => setVisible((v) => !v)}
          >
            {visible ? 'Ocultar' : 'Mostrar'}
          </button>
        </div>

        {error && (
          <p id="login-error" className={styles.error} role="alert">
            {error}
          </p>
        )}

        <button type="submit" className={`${styles.submit} ${enter}`} style={{ '--i': 5 }} disabled={checking}>
          {checking ? (
            <>
              <span className="spinner" aria-hidden="true" />
              Verificando...
            </>
          ) : (
            'Entrar'
          )}
        </button>
      </form>
    </div>
  )
}
