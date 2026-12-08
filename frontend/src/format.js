const COP = new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })

// 11700 -> "$11.700"; 0 -> "$0" (se quita el espacio duro que agrega Intl).
export const formatCOP = (n) => COP.format(n).replace(/\s/g, '')

// Igual que backend/app/services/products.py (002-a): sin tildes, sin mayúsculas, espacios colapsados.
export const normalizeText = (s) =>
  s.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().split(/\s+/).filter(Boolean).join(' ')

// Variantes: el término, sin "es" final (si quedan >= 3 letras) y sin "s" final (si quedan >= 3 letras).
function searchVariants(term) {
  const variants = [term]
  if (term.endsWith('es') && term.length - 2 >= 3) variants.push(term.slice(0, -2))
  if (term.endsWith('s') && term.length - 1 >= 3) variants.push(term.slice(0, -1))
  return variants
}

export function matchesSearch(name, term) {
  const normalizedTerm = normalizeText(term)
  if (!normalizedTerm) return true
  const normalizedName = normalizeText(name)
  return searchVariants(normalizedTerm).some((variant) => normalizedName.includes(variant))
}

export const isLowStock = (p) => p.stock <= p.min_stock

export const PAYMENT_METHODS = [
  { value: 'efectivo', label: 'Efectivo' },
  { value: 'tarjeta', label: 'Tarjeta' },
  { value: 'transferencia', label: 'Transferencia' },
]
