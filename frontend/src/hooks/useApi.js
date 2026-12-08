import { useCallback, useEffect, useState } from 'react'

// loader debe ser una función estable (importada de client.js).
// Conserva `data` durante un reload para que las pantallas no parpadeen.
export function useApi(loader) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [version, setVersion] = useState(0)

  const reload = useCallback(() => {
    setLoading(true)
    setError(null)
    setVersion((v) => v + 1)
  }, [])

  useEffect(() => {
    let active = true
    loader()
      .then((result) => {
        if (active) {
          setData(result)
          setLoading(false)
        }
      })
      .catch((err) => {
        if (active) {
          setError(err)
          setLoading(false)
        }
      })
    return () => {
      active = false
    }
  }, [loader, version])

  return { data, loading, error, reload }
}
