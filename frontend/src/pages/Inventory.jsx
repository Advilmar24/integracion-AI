import { useState } from 'react'
import { deactivateProduct, getProducts } from '../api/client'
import ProductForm from '../components/ProductForm'
import { Empty, ErrorBox, Loading, Notice } from '../components/StatusMessage'
import { formatCOP, isLowStock, matchesSearch } from '../format'
import { useApi } from '../hooks/useApi'
import styles from './Inventory.module.css'

export default function Inventory() {
  const { data: products, loading, error, reload } = useApi(getProducts)
  const [search, setSearch] = useState('')
  // null = formulario cerrado; { product: null } = nuevo; { product } = editar
  const [form, setForm] = useState(null)
  const [notice, setNotice] = useState(null)
  const [actionError, setActionError] = useState(null)

  function handleSaved(saved) {
    const verb = form?.product ? 'guardado' : 'creado'
    setForm(null)
    setActionError(null)
    setNotice(`Producto «${saved.name}» ${verb}`)
    reload()
  }

  async function handleDeactivate(product) {
    const ok = window.confirm(
      `¿Desactivar «${product.name}»? Dejará de aparecer en Inventario y en Vender.`,
    )
    if (!ok) return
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
    }
  }

  function openForm(product) {
    setNotice(null)
    setActionError(null)
    setForm({ product })
  }

  const visible = (products ?? []).filter((p) => matchesSearch(p.name, search))

  return (
    <div>
      <div className={styles.top}>
        <h1 className={styles.title}>Inventario</h1>
        <button type="button" onClick={() => openForm(null)}>
          + Nuevo producto
        </button>
      </div>

      {form && (
        <ProductForm
          key={form.product?.id ?? 'new'}
          initial={form.product}
          onSaved={handleSaved}
          onCancel={() => setForm(null)}
        />
      )}
      {notice && <Notice>{notice}</Notice>}
      {actionError && <ErrorBox message={actionError} />}

      <input
        type="search"
        className={styles.search}
        placeholder="Buscar producto..."
        aria-label="Buscar producto"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {!products && loading && <Loading />}
      {error && <ErrorBox message={error.message} onRetry={reload} />}
      {products && products.length === 0 && (
        <Empty>No hay productos. Crea el primero con «+ Nuevo producto».</Empty>
      )}
      {products && products.length > 0 && visible.length === 0 && <Empty>No hay productos con ese nombre</Empty>}

      {visible.length > 0 && (
        <table className={styles.table}>
          <thead>
            <tr>
              <th>Producto</th>
              <th>Categoría</th>
              <th>Precio</th>
              <th>Stock</th>
              <th>Estado</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((p) => (
              <tr key={p.id}>
                <td>{p.name}</td>
                <td>{p.category}</td>
                <td>{formatCOP(p.price)}</td>
                <td>{p.stock}</td>
                <td className={isLowStock(p) ? styles.low : styles.ok}>{isLowStock(p) ? 'Bajo' : 'OK'}</td>
                <td className={styles.actions}>
                  <button type="button" onClick={() => openForm(p)}>
                    Editar
                  </button>
                  <button type="button" className={styles.danger} onClick={() => handleDeactivate(p)}>
                    Desactivar
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
