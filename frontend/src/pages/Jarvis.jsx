import { createPortal } from 'react-dom'
import { getSummaryToday } from '../api/client'
import JarvisChat from '../components/JarvisChat'
import SendSummaryButton from '../components/SendSummaryButton'
import { ErrorBox } from '../components/StatusMessage'
import { formatCOP } from '../format'
import { useApi } from '../hooks/useApi'
import { useCountUp } from '../hooks/useCountUp'
import styles from './Jarvis.module.css'

const DATE = new Intl.DateTimeFormat('es-CO', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' })

// "2026-12-09" (día de Colombia que da el backend) -> "miércoles, 9 de diciembre"
const formatDay = (iso) => DATE.format(new Date(`${iso}T12:00:00Z`))

function Stat({ label, value, format = (n) => n, tone, i }) {
  const shown = useCountUp(value ?? 0, 700)
  return (
    <div className={`${styles.stat} rise`} style={{ '--i': i }}>
      <span className={styles.statLabel}>{label}</span>
      <span className={`${styles.statValue} num ${tone ?? ''}`}>{value === null ? '—' : format(shown)}</span>
    </div>
  )
}

export default function Jarvis() {
  const { data, error, reload } = useApi(getSummaryToday)

  return (
    <div className={styles.page}>
      {/* Fondo inmersivo: estrellas, nebulosa y viñeta. Va en <body> para que "fixed" cubra
          toda la pantalla aunque la página tenga transform/filter durante su animación de entrada. */}
      {createPortal(
        <div className={styles.space} aria-hidden="true">
          <span className={styles.starsFar} />
          <span className={styles.stars} />
          <span className={styles.nebula} />
          <span className={styles.vignette} />
        </div>,
        document.body,
      )}

      {/* HUD compacto del resumen del día */}
      <section className={styles.summary} aria-labelledby="summary-title">
        <div className={`${styles.summaryHead} rise`}>
          <h1 id="summary-title" className={styles.title}>
            Resumen del día
          </h1>
          <p className={styles.date}>{data ? formatDay(data.date) : 'Cargando...'}</p>
        </div>
        <div className={styles.stats}>
          <Stat i={1} label="Vendido hoy" value={data?.total ?? null} format={formatCOP} />
          <Stat i={2} label="Ventas hoy" value={data?.sales_count ?? null} />
          <Stat
            i={3}
            label="Productos bajos"
            value={data?.low_stock_count ?? null}
            tone={data?.low_stock_count ? styles.warn : ''}
          />
        </div>
        <div className={`${styles.summaryAction} rise`} style={{ '--i': 4 }}>
          <SendSummaryButton />
        </div>
      </section>
      {error && <ErrorBox message={error.message} onRetry={reload} />}

      <JarvisChat />
    </div>
  )
}
