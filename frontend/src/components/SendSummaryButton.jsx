import { useState } from 'react'
import { sendDailySummary } from '../api/client'
import { ErrorBox, Notice } from './StatusMessage'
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
    <section className={styles.box}>
      <button type="button" className={styles.button} onClick={handleClick} disabled={sending}>
        {sending ? 'Enviando...' : 'Enviar resumen'}
      </button>
      {done && <Notice>{SUMMARY_REQUESTED}</Notice>}
      {error && <ErrorBox message={error.message} />}
    </section>
  )
}
