import { useState } from 'react'
import { sendDailySummary } from '../api/client'
import styles from './SendSummaryButton.module.css'

export const SUMMARY_REQUESTED =
  'Se pidió el envío del resumen. Revisa el correo (y la carpeta de spam) en unos minutos.'

export default function SendSummaryButton() {
  const [sending, setSending] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState(null)

  async function handleClick() {
    if (sending) return
    setSending(true)
    setDone(false)
    setError(null)
    try {
      await sendDailySummary()
      setDone(true)
    } catch (err) {
      setError(err)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className={styles.box}>
      <button type="button" className={`${styles.button} ghost`} onClick={handleClick} disabled={sending}>
        {sending ? (
          <>
            <span className="spinner" aria-hidden="true" />
            Enviando...
          </>
        ) : (
          <>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 5h18v14H3z" />
              <path d="m3 6 9 7 9-7" />
            </svg>
            Enviar resumen
          </>
        )}
      </button>
      {done && (
        <p className={styles.done} role="status">
          {SUMMARY_REQUESTED}
        </p>
      )}
      {error && (
        <p className={styles.error} role="alert">
          {error.message}
        </p>
      )}
    </div>
  )
}
