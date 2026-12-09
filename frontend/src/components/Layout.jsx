import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { notifyUnauthorized } from '../api/session'
import styles from './Layout.module.css'

const LINKS = [
  { to: '/vender', label: 'Vender' },
  { to: '/inventario', label: 'Inventario' },
  { to: '/jarvis', label: 'Jarvis' },
]

const CLOCK = new Intl.DateTimeFormat('es-CO', {
  timeZone: 'America/Bogota',
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  hour: 'numeric',
  minute: '2-digit',
})

function useBogotaClock() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 30_000)
    return () => clearInterval(id)
  }, [])
  return CLOCK.format(now)
}

export default function Layout() {
  const location = useLocation()
  const navRef = useRef(null)
  const [indicator, setIndicator] = useState(null)
  const clock = useBogotaClock()

  // El indicador se desliza hasta el enlace activo
  useLayoutEffect(() => {
    function place() {
      const active = navRef.current?.querySelector('[aria-current="page"]')
      if (!active) return setIndicator(null)
      setIndicator({ left: active.offsetLeft, width: active.offsetWidth })
    }
    place()
    window.addEventListener('resize', place)
    return () => window.removeEventListener('resize', place)
  }, [location.pathname])

  // Cada sección empieza arriba
  useEffect(() => {
    window.scrollTo({ top: 0 })
  }, [location.pathname])

  return (
    <div className={styles.shell}>
      <div className={styles.bar}>
        <header className={`${styles.header} glass`}>
          <span className={styles.brand}>
            <span className={styles.mark} aria-hidden="true" />
            Mi Tienda
          </span>

          <nav className={styles.nav} ref={navRef} aria-label="Secciones">
            {indicator && (
              <span
                className={styles.indicator}
                style={{ transform: `translateX(${indicator.left}px)`, width: indicator.width }}
                aria-hidden="true"
              />
            )}
            {LINKS.map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) => `${styles.link} ${isActive ? styles.active : ''}`}
              >
                {label}
              </NavLink>
            ))}
          </nav>

          <div className={styles.side}>
            <span className={styles.clock}>
              <span className={styles.live} aria-hidden="true" />
              {clock}
            </span>
            <button type="button" className={`${styles.logout} ghost`} onClick={notifyUnauthorized}>
              Salir
            </button>
          </div>
        </header>
      </div>

      <main className={styles.main}>
        <div key={location.pathname} className={styles.page}>
          <Outlet />
        </div>
      </main>
    </div>
  )
}
