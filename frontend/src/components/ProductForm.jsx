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
  const [saving, setSaving] = useState(false)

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
      setError(problem)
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
      setError(err.message)
      setSaving(false)
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      <h2 className={styles.title}>{initial ? `Editar «${initial.name}»` : 'Nuevo producto'}</h2>
      <div className={styles.fields}>
        <label className={styles.field}>
          Nombre
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        <label className={styles.field}>
          Categoría
          <input type="text" value={category} onChange={(e) => setCategory(e.target.value)} />
        </label>
        <label className={styles.field}>
          Precio
          <input type="text" inputMode="numeric" value={price} onChange={(e) => setPrice(e.target.value)} />
        </label>
        <label className={styles.field}>
          Stock
          <input type="text" inputMode="numeric" value={stock} onChange={(e) => setStock(e.target.value)} />
        </label>
        <label className={styles.field}>
          Stock mínimo
          <input
            type="text"
            inputMode="numeric"
            value={minStock}
            onChange={(e) => setMinStock(e.target.value)}
          />
        </label>
      </div>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      <div className={styles.actions}>
        <button type="submit" disabled={saving}>
          {saving ? 'Guardando...' : 'Guardar'}
        </button>
        <button type="button" className={styles.cancel} onClick={onCancel}>
          Cancelar
        </button>
      </div>
    </form>
  )
}
