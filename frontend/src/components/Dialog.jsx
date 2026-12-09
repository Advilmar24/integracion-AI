import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import styles from './Dialog.module.css'

// Capa modal de vidrio: panel lateral (side) o diálogo centrado. Esc y el fondo la cierran.
export default function Dialog({ title, onClose, side = false, children }) {
  const panelRef = useRef(null)
  const closeRef = useRef(onClose)

  useEffect(() => {
    closeRef.current = onClose
  })

  // Solo al abrir: enfocar el primer control, escuchar Esc y devolver el foco al cerrar
  useEffect(() => {
    const previous = document.activeElement
    panelRef.current?.querySelector('input, button, select')?.focus()
    const onKey = (e) => {
      if (e.key === 'Escape') closeRef.current()
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
      previous?.focus?.()
    }
  }, [])

  // Portal a <body>: las animaciones de la página no deben atrapar la capa fija
  return createPortal(
    <div className={styles.backdrop} onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div
        ref={panelRef}
        className={`${styles.panel} ${side ? styles.side : styles.center} glass`}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        {children}
      </div>
    </div>,
    document.body,
  )
}
