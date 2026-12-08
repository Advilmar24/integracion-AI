import styles from './StatusMessage.module.css'

export function Loading({ text = 'Cargando...' }) {
  return (
    <p className={styles.loading} role="status">
      {text}
    </p>
  )
}

export function Empty({ children }) {
  return <p className={styles.empty}>{children}</p>
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className={styles.error} role="alert">
      <p className={styles.errorText}>{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry}>
          Reintentar
        </button>
      )}
    </div>
  )
}

export function Notice({ children }) {
  return (
    <div className={styles.notice} role="status">
      {children}
    </div>
  )
}
