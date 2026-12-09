import { useCallback, useEffect, useState } from 'react'
import { AGENT_URL, API_URL, checkHealth } from '../api/client'
import styles from './Home.module.css'

const STATUS = {
  checking: { label: 'Comprobando...', className: styles.checking },
  online: { label: 'En línea', className: styles.online },
  offline: { label: 'Sin conexión', className: styles.offline },
}

function ServiceCard({ title, status }) {
  const { label, className } = STATUS[status]
  return (
    <section className={styles.card}>
      <h2 className={styles.cardTitle}>{title}</h2>
      <p className={`${styles.status} ${className}`} role="status">
        {label}
      </p>
    </section>
  )
}

export default function Home() {
  const [backend, setBackend] = useState('checking')
  const [agent, setAgent] = useState('checking')

  // Los estados se actualizan cuando responde cada comprobación (no dentro del efecto).
  const check = useCallback(
    () =>
      Promise.all([
        checkHealth(API_URL).then((ok) => setBackend(ok ? 'online' : 'offline')),
        checkHealth(AGENT_URL).then((ok) => setAgent(ok ? 'online' : 'offline')),
      ]),
    [],
  )

  useEffect(() => {
    check()
  }, [check])

  function runChecks() {
    setBackend('checking')
    setAgent('checking')
    check()
  }

  const checking = backend === 'checking' || agent === 'checking'

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>Mi Tienda POS</h1>
      <div className={styles.cards}>
        <ServiceCard title="Backend" status={backend} />
        <ServiceCard title="Agente Jarvis" status={agent} />
      </div>
      <button className={styles.retry} onClick={runChecks} disabled={checking}>
        Reintentar
      </button>
    </main>
  )
}
