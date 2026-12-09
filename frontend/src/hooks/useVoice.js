import { useCallback, useEffect, useRef, useState } from 'react'
import { toSpeech } from '../speechText'

// Voz de Jarvis solo con lo que trae el navegador (spec 007): nada se graba ni se guarda en el sistema.
// - Dictado: SpeechRecognition en español de Colombia.
// - Lectura: speechSynthesis con una voz en español (en Windows/Edge, las voces de Microsoft),
//   grave y pausada. Los montos se leen en pesos en palabras (toSpeech).

const Recognition = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null
const synth = typeof window !== 'undefined' ? window.speechSynthesis : null

const VOICE_KEY = 'jarvis_voice' // solo el nombre de la voz elegida (no es un secreto)
const PITCH = 0.82
const RATE = 0.96

// Preferencia: voces masculinas conocidas en español (Microsoft y Google), luego cualquier voz en español
const PREFERRED = /(gonzalo|jorge|raul|raúl|pablo|alvaro|álvaro|diego|andres|andrés|enrique|carlos|google español)/i

function spanishVoices() {
  return (synth?.getVoices() ?? []).filter((v) => v.lang?.toLowerCase().startsWith('es'))
}

function pickDefault(voices) {
  return (
    voices.find((v) => PREFERRED.test(v.name) && /co/i.test(v.lang)) ??
    voices.find((v) => PREFERRED.test(v.name) && /us|mx/i.test(v.lang)) ??
    voices.find((v) => PREFERRED.test(v.name)) ??
    voices[0] ??
    null
  )
}

const MIC_ERRORS = {
  'not-allowed': 'Sin permiso para el micrófono. Puedes escribir tu pregunta.',
  'service-not-allowed': 'Sin permiso para el micrófono. Puedes escribir tu pregunta.',
  'no-speech': 'No te escuché. Intenta de nuevo o escribe tu pregunta.',
  'audio-capture': 'No se encontró un micrófono. Puedes escribir tu pregunta.',
  network: 'El dictado necesita internet. Puedes escribir tu pregunta.',
}

export function useVoice({ onFinal }) {
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const [speaking, setSpeaking] = useState(false)
  const [voices, setVoices] = useState([])
  const [voiceName, setVoiceName] = useState(() => localStorage.getItem(VOICE_KEY) ?? '')
  const [micError, setMicError] = useState(null)
  const recRef = useRef(null)
  const finalRef = useRef(onFinal)

  useEffect(() => {
    finalRef.current = onFinal
  })

  // Las voces del sistema llegan tarde en algunos navegadores
  useEffect(() => {
    if (!synth) return
    const load = () => setVoices(spanishVoices())
    load()
    synth.addEventListener('voiceschanged', load)
    return () => {
      synth.removeEventListener('voiceschanged', load)
      synth.cancel()
      recRef.current?.abort()
    }
  }, [])

  const voice = voices.find((v) => v.name === voiceName) ?? pickDefault(voices)

  const chooseVoice = useCallback((name) => {
    setVoiceName(name)
    localStorage.setItem(VOICE_KEY, name)
  }, [])

  const stopSpeaking = useCallback(() => {
    synth?.cancel()
    setSpeaking(false)
  }, [])

  const speak = useCallback(
    (text) => {
      if (!synth || !voice) return
      synth.cancel()
      const u = new SpeechSynthesisUtterance(toSpeech(text))
      u.voice = voice
      u.lang = voice.lang
      u.pitch = PITCH
      u.rate = RATE
      u.onstart = () => setSpeaking(true)
      u.onend = () => setSpeaking(false)
      u.onerror = () => setSpeaking(false)
      synth.speak(u)
    },
    [voice],
  )

  const stopListening = useCallback(() => {
    recRef.current?.stop()
  }, [])

  const startListening = useCallback(() => {
    if (!Recognition) return
    stopSpeaking()
    setMicError(null)
    setInterim('')
    const rec = new Recognition()
    rec.lang = 'es-CO'
    rec.interimResults = true
    rec.maxAlternatives = 1
    let finalText = ''
    rec.onresult = (e) => {
      let live = ''
      for (const r of e.results) {
        if (r.isFinal) finalText = r[0].transcript
        else live += r[0].transcript
      }
      setInterim(finalText || live)
    }
    rec.onerror = (e) => {
      if (e.error !== 'aborted') setMicError(MIC_ERRORS[e.error] ?? 'El dictado falló. Puedes escribir tu pregunta.')
    }
    rec.onend = () => {
      setListening(false)
      setInterim('')
      if (finalText.trim()) finalRef.current(finalText.trim())
    }
    recRef.current = rec
    setListening(true)
    rec.start()
  }, [stopSpeaking])

  return {
    canListen: Boolean(Recognition) && window.isSecureContext,
    canSpeak: Boolean(synth) && voices.length > 0,
    listening,
    interim,
    speaking,
    micError,
    voices,
    voice,
    chooseVoice,
    startListening,
    stopListening,
    speak,
    stopSpeaking,
  }
}
