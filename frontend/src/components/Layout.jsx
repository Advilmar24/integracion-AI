import { NavLink, Outlet } from 'react-router-dom'
import styles from './Layout.module.css'

const LINKS = [
  { to: '/inventario', label: 'Inventario' },
  { to: '/vender', label: 'Vender' },
  { to: '/jarvis', label: 'Jarvis' },
]

export default function Layout() {
  return (
    <>
      <header className={styles.header}>
        <span className={styles.brand}>Mi Tienda POS</span>
        <nav className={styles.nav}>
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
      </header>
      <main className={styles.main}>
        <Outlet />
      </main>
    </>
  )
}
