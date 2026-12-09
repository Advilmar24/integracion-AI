import { useState } from 'react'
import { askJarvis } from '../api/agent'
import { ErrorBox, Loading } from './StatusMessage'
import styles from './JarvisChat.module.css'

export default function JarvisChat() {
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(null)
  const [lastQuestion, setLastQuestion] = useState('')

  async function send(question) {
    const q = question.trim()
    if (!q || pending) return
    setPending(true)
    setError(null)
    setLastQuestion(q)
    try {
      const data = await askJarvis(q)
      setMessages((prev) => [
        ...prev,
        { question: q, answer: data.answer, tools: data.tools_used ?? [] },
      ])
      setText('')
    } catch (e) {
      setError(e.message)
    } finally {
      setPending(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    send(text)
  }

  return (
    <section className={styles.chat}>
      <h2 className={styles.title}>Pregúntale a Jarvis</h2>
      {messages.length === 0 && (
        <p className={styles.help}>Pregunta por las ventas de hoy, el stock o lo más vendido.</p>
      )}
      {messages.map((m, i) => (
        <div key={i} className={styles.message}>
          <p className={styles.question}>Tú: {m.question}</p>
          <p className={styles.answer}>Jarvis: {m.answer}</p>
          {m.tools.map((name) => (
            <p key={name} className={styles.tool}>
              Herramienta: {name}
            </p>
          ))}
        </div>
      ))}
      {(pending || error) && lastQuestion && (
        <p className={styles.question}>Tú: {lastQuestion}</p>
      )}
      {pending && <Loading text="Pensando..." />}
      {error && <ErrorBox message={error} onRetry={() => send(lastQuestion)} />}
      <form className={styles.form} onSubmit={handleSubmit}>
        <input
          className={styles.input}
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Escribe tu pregunta..."
          maxLength={300}
          aria-label="Pregunta"
        />
        <button
          type="submit"
          className={styles.button}
          disabled={pending || text.trim() === ''}
        >
          Enviar
        </button>
      </form>
    </section>
  )
}
