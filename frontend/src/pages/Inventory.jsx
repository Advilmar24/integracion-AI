import { useCallback, useState } from 'react'
import { deactivateProduct, getProducts } from '../api/client'
import Dialog from '../components/Dialog'
import ProductForm from '../components/ProductForm'
import { Empty, ErrorBox, Loading, Notice } from '../components/StatusMessage'
import { formatCOP, isLowStock, matchesSearch } from '../format'
import { useApi } from '../hooks/useApi'
import styles from './Inventory.module.css'

const stateOf = (p) => (p.stock === 0 ? 'out' : isLowStock(p) ? 'low' : 'ok')
const STATE_LABEL = { ok: 'OK', low: 'Bajo', out: 'Agotado' }

const FILTERS = [
  { id: 'all', label: 'Todos', test: () => true },
  { id: 'low', label: 'Stock bajo', test: (p) => stateOf(p) === 'low' },
  { id: 'out', label: 'Agotados', test: (p) => stateOf(p) === 'out' },
]

export default function Inventory() {
  const { data: products, loading, error, reload } = useApi(getProducts)
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  // null = formulario cerrado; { product: null } = nuevo; { product } = editar
  const [form, setForm] = useState(null)
  const [confirming, setConfirming] = useState(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState(null)
  const [actionError, setActionError] = useState(null)

  const closeForm = useCallback(() => setForm(null), [])
  const closeConfirm = useCallback(() => setConfirming(null), [])

  function handleSaved(saved) {
    const verb = form?.product ? 'guardado' : 'creado'
    setForm(null)
    setActionError(null)
    setNotice(`Producto «${saved.name}» ${verb}`)
    reload()
  }

  async function handleDeactivate() {
    const product = confirming
    if (!product || busy) return
    setBusy(true)
    setNotice(null)
    setActionError(null)
    try {
      await deactivateProduct(product.id)
      setNotice(`Producto «${product.name}» desactivado`)
      reload()
    } catch (err) {
      setActionError(err.message)
      // 404: otra persona ya lo desactivó; refrescar para que desaparezca de la lista
      if (err.status === 404) reload()
    } finally {
      setBusy(false)
      setConfirming(null)
    }
  }

  function openForm(product) {
    setNotice(null)
    setActionError(null)
    setForm({ product })
  }

  const list = products ?? []
  const active = FILTERS.find((f) => f.id === filter)
  const visible = list.filter((p) => matchesSearch(p.name, search) && active.test(p))
  const lowCount = list.filter((p) => stateOf(p) !== 'ok').length

  return (
    <div>
      <div className={styles.top}>
        <div>
          <h1 className={`${styles.title} rise`}>Inventario</h1>
          {products && (
            <p className={`${styles.sub} rise`} style={{ '--i': 1 }}>
              {list.length} productos activos
              {lowCount > 0 && <> · <span className={styles.subLow}>{lowCount} necesitan reposición</span></>}
            </p>
          )}
        </div>
        <button type="button" className={`${styles.newBtn} rise`} style={{ '--i': 2 }} onClick={() => openForm(null)}>
          <span aria-hidden="true">+</span> Nuevo producto
        </button>
      </div>

      {products && (
        <div className={styles.counts} role="group" aria-label="Filtrar productos">
          {FILTERS.map((f, i) => {
            const n = list.filter(f.test).length
            return (
              <button
                key={f.id}
                type="button"
                className={`${styles.countCard} glass rise ${filter === f.id ? styles.countOn : ''}`}
                style={{ '--i': i + 3 }}
                aria-pressed={filter === f.id}
                onClick={() => setFilter(f.id)}
              >
                <span className={styles.countLabel}>{f.label}</span>
                <span className={`${styles.countValue} num ${n === 0 ? styles.zero : ''}`}>{n}</span>
              </button>
            )
          })}
        </div>
      )}

      {notice && <Notice>{notice}</Notice>}
      {actionError && <ErrorBox message={actionError} />}

      <div className={`${styles.panel} glass rise`} style={{ '--i': 6 }}>
        <div className={styles.panelHead}>
          <label className={styles.searchBox}>
            <span className="sr-only">Buscar producto</span>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-3.5-3.5" />
            </svg>
            <input
              type="search"
              placeholder="Buscar producto..."
              aria-label="Buscar producto"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
        </div>

        {!products && loading && <Loading />}
        {error && <ErrorBox message={error.message} onRetry={reload} />}
        {products && products.length === 0 && (
          <Empty>No hay productos. Crea el primero con «+ Nuevo producto».</Empty>
        )}
        {products && products.length > 0 && visible.length === 0 && (
          <Empty>{search ? 'No hay productos con ese nombre' : 'Ningún producto en este filtro'}</Empty>
        )}

        {visible.length > 0 && (
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Producto</th>
                <th className={styles.right}>Precio</th>
                <th className={styles.right}>Stock</th>
                <th>Estado</th>
                <th>
                  <span className="sr-only">Acciones</span>
                </th>
              </tr>
            </thead>
            <tbody key={`${filter}-${search}`}>
              {visible.map((p, i) => {
                const state = stateOf(p)
                return (
                  <tr key={p.id} className={styles.row} style={{ '--i': i }}>
                    <td>
                      <span className={styles.name}>{p.name}</span>
                      <span className={styles.cat}>{p.category}</span>
                    </td>
                    <td className={`${styles.right} num`}>{formatCOP(p.price)}</td>
                    <td className={styles.right}>
                      <span className={`${styles.stock} num`}>{p.stock}</span>
                      <span className={styles.min}>mín. {p.min_stock}</span>
                    </td>
                    <td>
                      <span className={`${styles.pill} ${styles[state]}`}>{STATE_LABEL[state]}</span>
                    </td>
                    <td className={styles.actions}>
                      <button
                        type="button"
                        className={`${styles.action} ghost`}
                        aria-label={`Editar ${p.name}`}
                        onClick={() => openForm(p)}
                      >
                        Editar
                      </button>
                      <button
                        type="button"
                        className={`${styles.action} ${styles.danger}`}
                        aria-label={`Desactivar ${p.name}`}
                        onClick={() => setConfirming(p)}
                      >
                        Desactivar
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {form && (
        <Dialog side title={form.product ? `Editar ${form.product.name}` : 'Nuevo producto'} onClose={closeForm}>
          <ProductForm
            key={form.product?.id ?? 'new'}
            initial={form.product}
            onSaved={handleSaved}
            onCancel={closeForm}
          />
        </Dialog>
      )}

      {confirming && (
        <Dialog title="Desactivar producto" onClose={closeConfirm}>
          <h2 className={styles.confirmTitle}>¿Desactivar «{confirming.name}»?</h2>
          <p className={styles.confirmText}>
            Dejará de aparecer en Inventario y en Vender. Las ventas que ya tiene no cambian.
          </p>
          <div className={styles.confirmActions}>
            <button type="button" className="ghost" onClick={closeConfirm}>
              Cancelar
            </button>
            <button type="button" className={styles.dangerSolid} disabled={busy} onClick={handleDeactivate}>
              {busy ? 'Desactivando...' : 'Desactivar'}
            </button>
          </div>
        </Dialog>
      )}
    </div>
  )
}
