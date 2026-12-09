import { useEffect, useRef, useState } from 'react'
import { askJarvis } from '../api/agent'
import { useVoice } from '../hooks/useVoice'
import JarvisCore from './JarvisCore'
import styles from './JarvisChat.module.css'

const MAX = 300
// Mismo corte que el diseño fijo de escritorio en JarvisChat.module.css y Jarvis.module.css
const FIXED_LAYOUT = '(min-width: 1024px) and (min-height: 600px)'

const SUGGESTIONS = [
  '¿Cuánto vendí hoy?',
  '¿Qué productos tienen stock bajo?',
  '¿Cuáles son los 3 más vendidos?',
  '¿Cuánto cuesta el café?',
]

// Nombre de cada herramienta del agente tal como lo lee la persona
const TOOL_LABEL = {
  ventas_del_dia: 'Ventas del día',
  productos_con_stock_bajo: 'Stock bajo',
  consultar_stock: 'Consulta de stock',
  productos_mas_vendidos: 'Más vendidos',
  listar_productos: 'Catálogo',
  ventas_del_periodo: 'Ventas por fecha',
  ayuda_del_sistema: 'Guía del sistema',
}


const NO_VOICE ='La voz no está disponible en este navegador; escribe tu pregunta'

// Título bajo el núcleo según lo que hace Jarvis
const TITLE = {
  idle: 'Pregúntale a Jarvis',
  listening: 'Te escucho...',
  thinking: 'Jarvis está consultando...',
  speaking: 'Jarvis está hablando...',
}

// Línea de estado tipo HUD sobre el título
const STATUS = {
  idle: 'En espera',
  listening: 'Escuchando',
  thinking: 'Consultando datos',
  speaking: 'Hablando',
}

// La respuesta aparece palabra por palabra
function Reveal({ text }) {
  return text.split(' ').map((word, i) => (
    <span key={i} className={styles.word} style={{ '--w': i }}>
      {word}{' '}
    </span>
  ))
}

function Tools({ tools }) {
  if (tools.length === 0) return null
  return (
    <p className={styles.tools}>
      Consultó:{' '}
      {tools.map((name) => (
        <span key={name} className={styles.tool}>
          {TOOL_LABEL[name] ?? name}
        </span>
      ))}
    </p>
  )
}

export default function JarvisChat() {
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(null)
  const [lastQuestion, setLastQuestion] = useState('')
  const [pulse, setPulse] = useState(false) // pulso corto del núcleo cuando la respuesta no se lee en voz alta
  const [hiddenMicError, setHiddenMicError] = useState(null) // aviso del micrófono descartado al escribir
  const stageRef = useRef(null)
  const inputRef = useRef(null)
  const byVoiceRef = useRef(false) // ¿la última pregunta se dictó?

  const voice = useVoice({ onFinal: (spoken) => send(spoken, { byVoice: true }) })

  useEffect(() => {
    // Mantiene a la vista el escenario de respuesta, sin saltar si ya se ve. En escritorio la pantalla es fija
    // (la respuesta va al lado del núcleo), así que no se desplaza nada.
    if (window.matchMedia(FIXED_LAYOUT).matches) return
    if (messages.length > 0 || pending || error) {
      stageRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
  }, [messages, pending, error])

  useEffect(() => {
    if (!pulse) return
    const id = setTimeout(() => setPulse(false), 1800)
    return () => clearTimeout(id)
  }, [pulse])

  async function send(question, { byVoice = false } = {}) {
    const q = question.trim()
    if (!q || pending) return
    voice.stopSpeaking()
    byVoiceRef.current = byVoice
    setPending(true)
    setError(null)
    setLastQuestion(q)
    setText('')
    try {
      const data = await askJarvis(q)
      setMessages((prev) => [...prev, { question: q, answer: data.answer, tools: data.tools_used ?? [] }])
      if (byVoiceRef.current && voice.canSpeak) voice.speak(data.answer)
      else setPulse(true)
    } catch (e) {
      setError(e.message)
    } finally {
      setPending(false)
      inputRef.current?.focus()
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    send(text)
  }

  function toggleMic() {
    if (voice.listening) {
      voice.stopListening()
    } else {
      setHiddenMicError(null)
      voice.startListening() // también calla a Jarvis si estaba hablando
    }
  }

  // Prioridad: escuchando > pensando > hablando > reposo
  const state = voice.listening
    ? 'listening'
    : pending
      ? 'thinking'
      : voice.speaking || pulse
        ? 'speaking'
        : 'idle'
  const title = TITLE[state]
  const empty = messages.length === 0 && !pending && !error
  const showMicError = voice.micError && voice.micError !== hiddenMicError && !voice.listening
  const micLabel = !voice.canListen ? NO_VOICE : voice.listening ? 'Detener escucha' : 'Hablar con Jarvis'

  // En el escenario va lo más reciente: la pregunta en curso (pensando o con error) o la última respuesta.
  // Todo lo anterior pasa al historial plegable.
  const inFlight = (pending || error) && lastQuestion
  const latest = !inFlight && messages.length > 0 ? messages[messages.length - 1] : null
  const latestIndex = messages.length - 1
  const history = inFlight ? messages : messages.slice(0, -1)

  return (
    <section className={styles.chat} data-state={state} aria-labelledby="jarvis-title">
      {voice.canSpeak && (
        <label className={styles.voicePicker}>
          <span className="sr-only">Voz de Jarvis</span>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 9v6h4l5 4V5L8 9H4z" />
            <path d="M16.5 8.5a5 5 0 0 1 0 7" />
          </svg>
          <select
            value={voice.voice?.name ?? ''}
            onChange={(e) => voice.chooseVoice(e.target.value)}
          >
            {voice.voices.map((v) => (
              <option key={v.name} value={v.name}>
                {`${v.name} (${v.lang})`}
              </option>
            ))}
          </select>
        </label>
      )}

      <div className={styles.hero}>
        <div className={styles.coreWrap}>
          <JarvisCore state={state} size={560} />
        </div>
        <p className={styles.status}>
          <span className={styles.statusDot} aria-hidden="true" />
          <span key={state} className={styles.statusText}>
            {STATUS[state]}
          </span>
        </p>
        <h2 id="jarvis-title" className={styles.title}>
          <span key={title} className={styles.titleText}>
            {title}
          </span>
        </h2>
        {empty && (
          <p className={styles.help}>
            Responde con los datos reales de la tienda: ventas de hoy, catálogo, stock y lo más vendido. Solo
            consulta, nunca cambia nada.
          </p>
        )}
      </div>

      {empty && (
        <div className={styles.suggestions} role="group" aria-label="Preguntas sugeridas">
          {SUGGESTIONS.map((s, i) => (
            <button
              key={s}
              type="button"
              className={`${styles.suggestion} rise`}
              style={{ '--i': i + 2 }}
              onClick={() => send(s)}
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Escenario: lo último que Jarvis dice, grande y centrado bajo el núcleo */}
      <div ref={stageRef} className={styles.stage} aria-live="polite">
        {inFlight && (
          <div className={styles.stageTurn}>
            <p className={styles.asked}>
              <span className={styles.askedLabel}>Tú preguntaste:</span> {lastQuestion}
            </p>
            {pending && (
              <span className={styles.typing} role="status">
                <span />
                <span />
                <span />
                <span className="sr-only">Pensando...</span>
              </span>
            )}
            {error && (
              <div className={styles.errorBox} role="alert">
                <p>{error}</p>
                <button type="button" className="ghost" onClick={() => send(lastQuestion)}>
                  Reintentar
                </button>
              </div>
            )}
          </div>
        )}

        {latest && (
          <div key={latestIndex} className={styles.stageTurn}>
            <p className={styles.asked}>
              <span className={styles.askedLabel}>Tú preguntaste:</span> {latest.question}
            </p>
            <p className={styles.spoken}>
              <span className="sr-only">Jarvis: </span>
              <Reveal text={latest.answer} />
            </p>
            <Tools tools={latest.tools} />
            {(voice.canSpeak || voice.speaking) && (
              <div className={styles.answerActions}>
                {voice.canSpeak && (
                  <button
                    type="button"
                    className={`ghost ${styles.small}`}
                    onClick={() => voice.speak(latest.answer)}
                    aria-label="Escuchar respuesta"
                  >
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                      <path d="M4 9v6h4l5 4V5L8 9H4z" />
                      <path d="M16.5 8.5a5 5 0 0 1 0 7" />
                    </svg>
                    Escuchar
                  </button>
                )}
                {voice.speaking && (
                  <button
                    type="button"
                    className={`ghost ${styles.small}`}
                    onClick={voice.stopSpeaking}
                    aria-label="Detener la voz de Jarvis"
                  >
                    Silenciar
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {history.length > 0 && (
        <details className={styles.history}>
          <summary className={styles.historySummary}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M9 6l6 6-6 6" />
            </svg>
            Conversación anterior ({history.length})
          </summary>
          <div className={styles.thread}>
            {history.map((m, i) => (
              <div key={i} className={styles.turn}>
                <p className={styles.question}>
                  <span className="sr-only">Tú: </span>
                  {m.question}
                </p>
                <div className={styles.answer}>
                  <span className={styles.answerDot} aria-hidden="true" />
                  <div>
                    <p className={styles.answerText}>
                      <span className="sr-only">Jarvis: </span>
                      {m.answer}
                    </p>
                    <Tools tools={m.tools} />
                    {voice.canSpeak && (
                      <div className={styles.answerActions}>
                        <button
                          type="button"
                          className={`ghost ${styles.small}`}
                          onClick={() => voice.speak(m.answer)}
                          aria-label="Escuchar respuesta"
                        >
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <path d="M4 9v6h4l5 4V5L8 9H4z" />
                            <path d="M16.5 8.5a5 5 0 0 1 0 7" />
                          </svg>
                          Escuchar
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </details>
      )}

      <div className={styles.dock}>
      <form className={styles.form} onSubmit={handleSubmit}>
        <input
          ref={inputRef}
          className={styles.input}
          type="text"
          value={voice.listening ? voice.interim : text}
          onChange={(e) => {
            setText(e.target.value)
            if (voice.micError) setHiddenMicError(voice.micError)
          }}
          readOnly={voice.listening}
          placeholder={voice.listening ? 'Escuchando...' : 'Escribe tu pregunta...'}
          maxLength={MAX}
          aria-label="Pregunta"
          aria-describedby="jarvis-count"
        />
        <span id="jarvis-count" className={`${styles.count} ${text.length > MAX - 30 ? styles.countNear : ''}`}>
          {text.length}/{MAX}
        </span>
        <button
          type="button"
          className={`${styles.mic} ${voice.listening ? styles.micOn : ''}`}
          onClick={toggleMic}
          disabled={!voice.canListen || (pending && !voice.listening)}
          aria-pressed={voice.canListen ? voice.listening : undefined}
          aria-label={micLabel}
          title={micLabel}
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="9" y="3" width="6" height="11" rx="3" />
            <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" />
          </svg>
        </button>
        <button
          type="submit"
          className={styles.send}
          disabled={pending || text.trim() === ''}
          aria-label="Enviar"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 12h14M13 6l6 6-6 6" />
          </svg>
        </button>
      </form>
      {showMicError && (
        <p className={styles.micError} role="status">
          {voice.micError}
        </p>
      )}
      </div>
    </section>
  )
}
