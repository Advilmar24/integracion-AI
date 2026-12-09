import { getSummaryToday } from '../api/client'
import { ErrorBox, Loading } from '../components/StatusMessage'
import { formatCOP } from '../format'
import SendSummaryButton from '../components/SendSummaryButton'
import { useApi } from '../hooks/useApi'
import JarvisChat from '../components/JarvisChat'
import styles from './Jarvis.module.css'

function StatCard({ title, value }) {
  return (
    <section className={styles.card}>
      <h2 className={styles.cardTitle}>{title}</h2>
      <p className={styles.value}>{value}</p>
    </section>
  )
}

export default function Jarvis() {
  const { data, loading, error, reload } = useApi(getSummaryToday)

  return (
    <div>
      <h1 className={styles.title}>Resumen del día</h1>
      {data && <p className={styles.date}>{data.date}</p>}
      {!data && loading && <Loading />}
      {error && <ErrorBox message={error.message} onRetry={reload} />}
      {data && (
        <div className={styles.cards}>
          <StatCard title="Vendido hoy" value={formatCOP(data.total)} />
          <StatCard title="Ventas hoy" value={data.sales_count} />
          <StatCard title="Productos bajos" value={data.low_stock_count} />
        </div>
      )}
      <SendSummaryButton />
      <JarvisChat />
    </div>
  )
}
