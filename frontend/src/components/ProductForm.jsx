import { useState } from 'react'
import { createProduct, updateProduct } from '../api/client'
import styles from './ProductForm.module.css'

const INTEGER = /^-?[0-9]+$/

export default function ProductForm({ initial, onSaved, onCancel }) {
  const [name, setName] = useState(initial?.name ?? '')
  const [category, setCategory] = useState(initial?.category ?? '')
  const [price, setPrice] = useState(initial ? String(initial.price) : '')
  const [stock, setStock] = useState(initial ? String(initial.stock) : '')
  const [minStock, setMinStock] = useState(initial ? String(initial.min_stock) : '5')
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const [saving, setSaving] = useState(false)

  function fail(message) {
    setError(message)
    setAttempt((n) => n + 1)
  }

  function validate() {
    if (!name.trim()) return 'Nombre es obligatorio'
    if (!category.trim()) return 'Categoría es obligatoria'
    const numbers = [
      ['Precio', price],
      ['Stock', stock],
      ['Stock mínimo', minStock],
    ]
    for (const [label, value] of numbers) {
      if (!INTEGER.test(value.trim())) return `${label} debe ser un número entero, sin puntos ni letras`
    }
    return null
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving) return
    const problem = validate()
    if (problem) {
      fail(problem)
      return
    }
    const data = {
      name: name.trim(),
      category: category.trim(),
      price: Number(price.trim()),
      stock: Number(stock.trim()),
      min_stock: Number(minStock.trim()),
    }
    setSaving(true)
    setError(null)
    try {
      const saved = initial ? await updateProduct(initial.id, data) : await createProduct(data)
      onSaved(saved)
    } catch (err) {
      fail(err.message)
      setSaving(false)
    }
  }

  const fields = [
    { id: 'pf-name', label: 'Nombre', value: name, set: setName, wide: true },
    { id: 'pf-category', label: 'Categoría', value: category, set: setCategory, wide: true },
    { id: 'pf-price', label: 'Precio (COP)', value: price, set: setPrice, numeric: true },
    { id: 'pf-stock', label: 'Stock', value: stock, set: setStock, numeric: true },
    { id: 'pf-min', label: 'Stock mínimo', value: minStock, set: setMinStock, numeric: true, hint: 'Avisa cuando el stock llega a este número' },
  ]

  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      <div className={styles.head}>
        <h2 className={styles.title}>{initial ? `Editar «${initial.name}»` : 'Nuevo producto'}</h2>
        <button type="button" className={styles.close} aria-label="Cerrar" onClick={onCancel}>
          ×
        </button>
      </div>

      <div className={styles.fields}>
        {fields.map((f, i) => (
          <div key={f.id} className={`${styles.field} ${f.wide ? styles.wide : ''} rise`} style={{ '--i': i + 1 }}>
            <label htmlFor={f.id}>{f.label}</label>
            <input
              id={f.id}
              type="text"
              inputMode={f.numeric ? 'numeric' : undefined}
              value={f.value}
              aria-describedby={f.hint ? `${f.id}-hint` : undefined}
              onChange={(e) => f.set(e.target.value)}
            />
            {f.hint && (
              <small id={`${f.id}-hint`} className={styles.hint}>
                {f.hint}
              </small>
            )}
          </div>
        ))}
      </div>

      {error && (
        <p key={attempt} className={styles.error} role="alert">
          {error}
        </p>
      )}

      <div className={styles.actions}>
        <button type="button" className="ghost" onClick={onCancel}>
          Cancelar
        </button>
        <button type="submit" disabled={saving}>
          {saving ? (
            <>
              <span className="spinner" aria-hidden="true" />
              Guardando...
            </>
          ) : (
            'Guardar'
          )}
        </button>
      </div>
    </form>
  )
}
