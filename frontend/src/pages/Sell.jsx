import { useState } from 'react'
import { createSale, getProducts } from '../api/client'
import { Empty, ErrorBox, Loading } from '../components/StatusMessage'
import { PAYMENT_METHODS, formatCOP, isLowStock, matchesSearch } from '../format'
import { useApi } from '../hooks/useApi'
import { useCountUp } from '../hooks/useCountUp'
import styles from './Sell.module.css'

const TIMEOUT_MESSAGE =
  'No hubo respuesta del sistema. La venta pudo haberse guardado: revisa el resumen del día en Jarvis antes de volver a cobrar.'

const ALL = 'Todas'

export default function Sell() {
  const { data: products, loading, error, reload } = useApi(getProducts)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState(ALL)
  const [cart, setCart] = useState([])
  const [payment, setPayment] = useState('efectivo')
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [saleError, setSaleError] = useState(null)
  const [bumped, setBumped] = useState(null)

  function clearMessages() {
    setResult(null)
    setSaleError(null)
  }

  function addProduct(product) {
    clearMessages()
    setBumped({ id: product.id, n: Date.now() })
    setCart((current) => {
      const exists = current.some((line) => line.product_id === product.id)
      if (exists) {
        return current.map((line) =>
          line.product_id === product.id ? { ...line, quantity: line.quantity + 1 } : line,
        )
      }
      return [...current, { product_id: product.id, name: product.name, price: product.price, quantity: 1 }]
    })
  }

  function setQuantity(productId, quantity) {
    clearMessages()
    setCart((current) =>
      quantity <= 0
        ? current.filter((line) => line.product_id !== productId)
        : current.map((line) => (line.product_id === productId ? { ...line, quantity } : line)),
    )
  }

  function changeQuantity(productId, text) {
    if (!/^[0-9]+$/.test(text)) return
    setQuantity(productId, Number(text))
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

  const list = products ?? []
  const categories = [ALL, ...new Set(list.map((p) => p.category))]
  const visible = list.filter(
    (p) => matchesSearch(p.name, search) && (category === ALL || p.category === category),
  )
  const inCart = Object.fromEntries(cart.map((l) => [l.product_id, l.quantity]))
  const total = cart.reduce((sum, line) => sum + line.price * line.quantity, 0)
  const units = cart.reduce((sum, line) => sum + line.quantity, 0)
  const shownTotal = useCountUp(total)

  return (
    <div className={styles.layout}>
      <section className={styles.catalog} aria-labelledby="sell-title">
        <div className={styles.head}>
          <h1 id="sell-title" className={`${styles.title} rise`}>
            Vender
          </h1>
          <p className={`${styles.sub} rise`} style={{ '--i': 1 }}>
            Toca un producto para sumarlo a la venta.
          </p>
        </div>

        <div className={`${styles.tools} rise`} style={{ '--i': 2 }}>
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
          {categories.length > 2 && (
            <div className={styles.chips} role="group" aria-label="Filtrar por categoría">
              {categories.map((c) => (
                <button
                  key={c}
                  type="button"
                  className={`${styles.chip} ${category === c ? styles.chipOn : ''}`}
                  aria-pressed={category === c}
                  onClick={() => setCategory(c)}
                >
                  {c}
                </button>
              ))}
            </div>
          )}
        </div>

        {!products && loading && <Loading />}
        {error && <ErrorBox message={error.message} onRetry={reload} />}
        {products && products.length === 0 && <Empty>No hay productos activos. Créalos en Inventario.</Empty>}
        {products && products.length > 0 && visible.length === 0 && <Empty>No hay productos con ese nombre</Empty>}

        <div className={styles.grid}>
          {visible.map((p, i) => {
            const qty = inCart[p.id] ?? 0
            const soldOut = p.stock === 0
            const low = !soldOut && isLowStock(p)
            const fill = Math.min(100, Math.round((p.stock / Math.max(p.min_stock * 3, 1)) * 100))
            return (
              <button
                key={p.id}
                type="button"
                className={`${styles.tile} glass rise ${qty ? styles.tileOn : ''}`}
                style={{ '--i': i + 3 }}
                aria-label={`Agregar ${p.name}`}
                onClick={() => addProduct(p)}
              >
                {qty > 0 && (
                  <span
                    key={bumped?.id === p.id ? bumped.n : 'qty'}
                    className={styles.qtyBadge}
                    aria-hidden="true"
                  >
                    {qty}
                  </span>
                )}
                <span className={styles.cat}>{p.category}</span>
                <span className={styles.name}>{p.name}</span>
                <span className={`${styles.price} num`}>{formatCOP(p.price)}</span>
                <span className={styles.stockRow}>
                  <span className={styles.meter} aria-hidden="true">
                    <span
                      className={soldOut || low ? styles.meterLow : styles.meterOk}
                      style={{ width: `${soldOut ? 0 : Math.max(fill, 6)}%` }}
                    />
                  </span>
                  <span className={soldOut ? styles.soldOut : low ? styles.lowText : styles.stockText}>
                    {soldOut ? 'Agotado' : `${p.stock} en stock`}
                  </span>
                </span>
                <span className={styles.plus} aria-hidden="true">
                  +
                </span>
              </button>
            )
          })}
        </div>
      </section>

      <aside className={`${styles.cart} glass`} aria-labelledby="cart-title">
        <div className={styles.cartHead}>
          <h2 id="cart-title" className={styles.cartTitle}>
            Venta actual
          </h2>
          <span className={styles.count} key={units}>
            {units} {units === 1 ? 'unidad' : 'unidades'}
          </span>
        </div>

        {cart.length === 0 && !result && (
          <div className={styles.emptyCart}>
            <span className={styles.emptyRing} aria-hidden="true" />
            <p>Agrega productos para empezar una venta</p>
          </div>
        )}

        <ul className={styles.lines}>
          {cart.map((line) => (
            <li key={line.product_id} className={styles.line}>
              <div className={styles.lineInfo}>
                <span className={styles.lineName}>{line.name}</span>
                <span className={styles.lineUnit}>{formatCOP(line.price)} c/u</span>
              </div>
              <div className={styles.stepper}>
                <button
                  type="button"
                  aria-label={`Quitar una unidad de ${line.name}`}
                  onClick={() => setQuantity(line.product_id, line.quantity - 1)}
                >
                  −
                </button>
                <input
                  type="number"
                  min="0"
                  step="1"
                  aria-label={`Cantidad de ${line.name}`}
                  value={line.quantity}
                  onChange={(e) => changeQuantity(line.product_id, e.target.value)}
                />
                <button
                  type="button"
                  aria-label={`Sumar una unidad de ${line.name}`}
                  onClick={() => setQuantity(line.product_id, line.quantity + 1)}
                >
                  +
                </button>
              </div>
              <span className={`${styles.subtotal} num`}>{formatCOP(line.price * line.quantity)}</span>
              <button
                type="button"
                className={styles.remove}
                aria-label={`Quitar ${line.name}`}
                onClick={() => setQuantity(line.product_id, 0)}
              >
                ×
              </button>
            </li>
          ))}
        </ul>

        {result && (
          <div className={styles.success} role="status">
            <svg className={styles.check} viewBox="0 0 52 52" aria-hidden="true">
              <circle cx="26" cy="26" r="24" />
              <path d="m15 27 7 7 15-16" />
            </svg>
            <p className={styles.successTitle}>Venta {result.sale_id} registrada</p>
            <p className={`${styles.successTotal} num`}>Total: {formatCOP(result.total)}</p>
            {result.low_stock.length > 0 && (
              <p className={styles.successLow}>
                Quedaron en stock bajo: {result.low_stock.map((p) => `${p.name} (${p.stock})`).join(', ')}
              </p>
            )}
          </div>
        )}

        <div className={styles.checkout}>
          <div className={styles.totalRow}>
            <span className={styles.totalLabel}>
              Total
              <small>El sistema confirma el valor al cobrar</small>
            </span>
            <span className={`${styles.total} num`}>
              {formatCOP(shownTotal)}
            </span>
          </div>

          <fieldset className={styles.payment}>
            <legend className={styles.payLegend}>Método de pago</legend>
            <div className={styles.segments}>
              <span
                className={styles.segmentThumb}
                style={{ '--pos': PAYMENT_METHODS.findIndex((m) => m.value === payment) }}
                aria-hidden="true"
              />
              {PAYMENT_METHODS.map((m) => (
                <label key={m.value} className={`${styles.segment} ${payment === m.value ? styles.segmentOn : ''}`}>
                  <input
                    type="radio"
                    name="payment"
                    value={m.value}
                    checked={payment === m.value}
                    onChange={() => setPayment(m.value)}
                  />
                  {m.label}
                </label>
              ))}
            </div>
          </fieldset>

          <button
            type="button"
            className={styles.charge}
            disabled={cart.length === 0 || submitting}
            onClick={handleCharge}
          >
            {submitting ? (
              <>
                <span className="spinner" aria-hidden="true" />
                Cobrando...
              </>
            ) : (
              <>Cobrar {cart.length > 0 && <span className="num">{formatCOP(total)}</span>}</>
            )}
          </button>
          {saleError && <ErrorBox message={saleError} />}
        </div>
      </aside>
    </div>
  )
}
