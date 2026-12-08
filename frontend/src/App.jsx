import { useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { getKey, onUnauthorized } from './api/session'
import Layout from './components/Layout'
import Home from './pages/Home'
import Inventory from './pages/Inventory'
import Jarvis from './pages/Jarvis'
import Login from './pages/Login'
import Sell from './pages/Sell'

function PosRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/vender" element={<Sell />} />
        <Route path="/inventario" element={<Inventory />} />
        <Route path="/jarvis" element={<Jarvis />} />
        <Route path="*" element={<Navigate to="/vender" replace />} />
      </Route>
    </Routes>
  )
}

export default function App() {
  const [hasKey, setHasKey] = useState(() => getKey() !== null)

  useEffect(() => onUnauthorized(() => setHasKey(false)), [])

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/estado" element={<Home />} />
        <Route path="*" element={hasKey ? <PosRoutes /> : <Login onSuccess={() => setHasKey(true)} />} />
      </Routes>
    </BrowserRouter>
  )
}
