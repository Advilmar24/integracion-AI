import { useState } from 'react'
import { createSale, getProducts } from '../api/client'
import { Empty, ErrorBox, Loading, Notice } from '../components/StatusMessage'
import { PAYMENT_METHODS, formatCOP, matchesSearch } from '../format'
import { useApi } from '../hooks/useApi'
import styles from './Sell.module.css'

const TIMEOUT_MESSAGE =
  'No hubo respuesta del sistema. La venta pudo haberse guardado: revisa el resumen del día en Jarvis antes de volver a cobrar.'

export default function Sell() {
  const { data: products, loading, error, reload } = useApi(getProducts)
  const [search, setSearch] = useState('')
  const [cart, setCart] = useState([])
  const [payment, setPayment] = useState('efectivo')
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [saleError, setSaleError] = useState(null)

  function clearMessages() {
    setResult(null)
    setSaleError(null)
  }

  function addProduct(product) {
    clearMessages()
    setCart((current) => {
      const exists = current.some((line) => line.product_id === product.id)
      if (exists) {
        return current.map((line) =>
          line.product_id === product.id ? { ...line, quantity: line.quantity + 1 } : line,
        )
      }
      return [
        ...current,
        { product_id: product.id, name: product.name, price: product.price, quantity: 1 },
      ]
    })
  }

  function changeQuantity(productId, text) {
    if (!/^[0-9]+$/.test(text)) return
    clearMessages()
    const quantity = Number(text)
    setCart((current) =>
      quantity === 0
        ? current.filter((line) => line.product_id !== productId)
        : current.map((line) => (line.product_id === productId ? { ...line, quantity } : line)),
    )
  }

  function removeLine(productId) {
    clearMessages()
    setCart((current) => current.filter((line) => line.product_id !== productId))
  }

  async function handleCharge() {
    if (submitting || cart.length === 0) return
    setSubmitting(true)
    clearMessages()
    try {
      const sale = await createSale({
        payment_method: payment,
        items: cart.map(({ product_id, quantity }) => ({ product_id, quantity })),
      })
      setResult(sale)
      setCart([])
      setPayment('efectivo')
      reload()
    } catch (err) {
      setSaleError(err.status === 0 ? TIMEOUT_MESSAGE : err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const visible = (products ?? []).filter((p) => matchesSearch(p.name, search))
  const total = cart.reduce((sum, line) => sum + line.price * line.quantity, 0)

  return (
    <div className={styles.layout}>
      <section className={styles.products}>
        <h1 className={styles.title}>Vender</h1>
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
        {products && products.length === 0 && <Empty>No hay productos activos. Créalos en Inventario.</Empty>}
        {products && products.length > 0 && visible.length === 0 && (
          <Empty>No hay productos con ese nombre</Empty>
        )}
        <div className={styles.grid}>
          {visible.map((p) => (
            <article key={p.id} className={styles.card}>
              <h2 className={styles.cardName}>{p.name}</h2>
              <p className={styles.price}>{formatCOP(p.price)}</p>
              <p className={styles.stock}>
                Stock: {p.stock}
                {p.stock === 0 && <span className={styles.soldOut}> Agotado</span>}
              </p>
              <button type="button" aria-label={`Agregar ${p.name}`} onClick={() => addProduct(p)}>
                +
              </button>
            </article>
          ))}
        </div>
      </section>

      <aside className={styles.cart}>
        <h2 className={styles.cartTitle}>Carrito</h2>
        {cart.length === 0 && <p className={styles.hint}>Agrega productos para empezar una venta</p>}
        {cart.map((line) => (
          <div key={line.product_id} className={styles.line}>
            <span className={styles.lineName}>{line.name}</span>
            <input
              type="number"
              min="0"
              step="1"
              className={styles.qty}
              aria-label={`Cantidad de ${line.name}`}
              value={line.quantity}
              onChange={(e) => changeQuantity(line.product_id, e.target.value)}
            />
            <span className={styles.subtotal}>{formatCOP(line.price * line.quantity)}</span>
            <button type="button" className={styles.remove} onClick={() => removeLine(line.product_id)}>
              Quitar
            </button>
          </div>
        ))}
        <p className={styles.total}>TOTAL (referencia) {formatCOP(total)}</p>
        <label className={styles.payLabel} htmlFor="payment">
          Método de pago
        </label>
        <select id="payment" value={payment} onChange={(e) => setPayment(e.target.value)}>
          {PAYMENT_METHODS.map((m) => (
            <option key={m.value} value={m.value}>
              {m.label}
            </option>
          ))}
        </select>
        <button
          type="button"
          className={styles.charge}
          disabled={cart.length === 0 || submitting}
          onClick={handleCharge}
        >
          {submitting ? 'Cobrando...' : 'Cobrar'}
        </button>
        {saleError && <ErrorBox message={saleError} />}
        {result && (
          <Notice>
            <p className={styles.noticeLine}>Venta {result.sale_id} registrada</p>
            <p className={styles.noticeTotal}>Total: {formatCOP(result.total)}</p>
            {result.low_stock.length > 0 && (
              <p className={styles.noticeLine}>
                Quedaron en stock bajo: {result.low_stock.map((p) => `${p.name} (${p.stock})`).join(', ')}
              </p>
            )}
          </Notice>
        )}
      </aside>
    </div>
  )
}
