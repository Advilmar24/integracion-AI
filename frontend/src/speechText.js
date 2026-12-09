// Prepara el texto de Jarvis para leerlo en voz alta en español de Colombia (voz de Gemini y del navegador).
// - Montos en pesos ($115.800, $ 2.500, COP 9.800, 9.800 COP, $9800) → palabras + «pesos»:
//   «ciento quince mil ochocientos pesos». En Colombia el punto separa miles y la coma los decimales.
//   Decisión: los decimales tras la coma se dicen como centavos («$86.400,50» → «... pesos con cincuenta
//   centavos»); «,00» se ignora. Por compatibilidad también se acepta la coma como separador de miles
//   cuando va seguida de exactamente 3 cifras («$115,800»).
// - Los demás números («11 transacciones», «stock de 5») se dejan en cifras: los motores los leen bien.
// - Quita marcas de markdown (*, #, `, _ y viñetas al inicio de línea) y compacta los espacios.

const UNITS = [
  'cero', 'uno', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve',
  'diez', 'once', 'doce', 'trece', 'catorce', 'quince', 'dieciséis', 'diecisiete', 'dieciocho', 'diecinueve',
  'veinte', 'veintiuno', 'veintidós', 'veintitrés', 'veinticuatro', 'veinticinco', 'veintiséis', 'veintisiete',
  'veintiocho', 'veintinueve',
]
const TENS = ['', '', '', 'treinta', 'cuarenta', 'cincuenta', 'sesenta', 'setenta', 'ochenta', 'noventa']
const HUNDREDS = [
  '', 'ciento', 'doscientos', 'trescientos', 'cuatrocientos', 'quinientos', 'seiscientos', 'setecientos',
  'ochocientos', 'novecientos',
]

export const MAX_SPOKEN_NUMBER = 999_999_999_999

// 0..999. apocope: «uno» → «un» y «veintiuno» → «veintiún» (delante de un sustantivo: «un peso», «veintiún mil»).
function below1000(n, apocope) {
  if (n === 0) return ''
  if (n === 100) return 'cien'
  const parts = []
  const h = Math.floor(n / 100)
  const rest = n % 100
  if (h) parts.push(HUNDREDS[h])
  if (rest) {
    let words
    if (rest < 30) words = UNITS[rest]
    else {
      const u = rest % 10
      words = TENS[Math.floor(rest / 10)] + (u ? ` y ${UNITS[u]}` : '')
    }
    if (apocope) words = words.replace(/veintiuno$/, 'veintiún').replace(/uno$/, 'un')
    parts.push(words)
  }
  return parts.join(' ')
}

// 0..999.999
function below1e6(n, apocope) {
  const th = Math.floor(n / 1000)
  const rest = n % 1000
  const parts = []
  if (th === 1) parts.push('mil')
  else if (th > 1) parts.push(`${below1000(th, true)} mil`)
  if (rest) parts.push(below1000(rest, apocope))
  return parts.join(' ')
}

// Entero 0..999.999.999.999 en palabras. apocope=true para usarlo delante de un sustantivo («un peso»).
export function numberToWords(n, { apocope = false } = {}) {
  if (!Number.isInteger(n) || n < 0 || n > MAX_SPOKEN_NUMBER) return String(n)
  if (n === 0) return 'cero'
  const millions = Math.floor(n / 1_000_000)
  const rest = n % 1_000_000
  const parts = []
  if (millions === 1) parts.push('un millón')
  else if (millions > 1) parts.push(`${below1e6(millions, true)} millones`)
  if (rest) parts.push(below1e6(rest, apocope))
  return parts.join(' ')
}

// Monto entero en pesos (y centavos opcionales) en palabras
export function pesosToWords(pesos, cents = 0) {
  let words
  if (pesos === 1) words = 'un peso'
  else {
    const exactMillions = pesos >= 1_000_000 && pesos % 1_000_000 === 0
    words = `${numberToWords(pesos, { apocope: true })}${exactMillions ? ' de' : ''} pesos`
  }
  if (cents > 0) words += ` con ${cents === 1 ? 'un centavo' : `${numberToWords(cents, { apocope: true })} centavos`}`
  return words
}

// Entero: miles con punto (o coma + 3 cifras) o cifras seguidas. Decimales: coma + 1 o 2 cifras.
const INT = String.raw`\d{1,3}(?:[.,]\d{3})+|\d+`
const DEC = String.raw`(?:,(\d{1,2}))?`
const END = String.raw`(?![.,]?\d)` // no partir números como 1.5 o 12345,678
const PREFIXED = new RegExp(String.raw`(?:\$|\bCOP\b)\s?(${INT})${DEC}${END}(?:\s*(?:pesos|COP)\b)?`, 'gi')
const SUFFIXED = new RegExp(String.raw`(?<![\d.,])(${INT})${DEC}${END}\s?COP\b`, 'gi')

function amountToWords(match, intPart, decPart) {
  const pesos = Number(intPart.replace(/[.,]/g, ''))
  if (!Number.isSafeInteger(pesos) || pesos > MAX_SPOKEN_NUMBER) return match
  const cents = decPart ? Number(decPart.padEnd(2, '0')) : 0
  return pesosToWords(pesos, cents)
}

function stripMarkdown(text) {
  return String(text ?? '')
    .replace(/\r\n?/g, '\n')
    .replace(/^\s*(?:[-*+•]|\d+[.)])\s+/gm, '') // viñetas y listas numeradas al inicio de línea
    .replace(/[*#`_]+/g, '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    // Cada línea suelta (p. ej. una viñeta) termina en pausa para que no se lea todo de corrido
    .map((line, i, all) => (i < all.length - 1 && !/[.,;:!?…]$/.test(line) ? `${line}.` : line))
    .join(' ')
}

export function toSpeech(text) {
  return stripMarkdown(text)
    .replace(PREFIXED, amountToWords)
    .replace(SUFFIXED, amountToWords)
    .replace(/\s+/g, ' ')
    .trim()
}

// Autoprueba: node --input-type=module -e "import {_selfTest} from './src/speechText.js'; _selfTest()"
export function _selfTest() {
  const cases = [
    ['$115.800', 'ciento quince mil ochocientos pesos'],
    ['$86.400', 'ochenta y seis mil cuatrocientos pesos'],
    ['$86.400,50', 'ochenta y seis mil cuatrocientos pesos con cincuenta centavos'],
    ['$2.500', 'dos mil quinientos pesos'],
    ['$ 2.500', 'dos mil quinientos pesos'],
    ['$1.000', 'mil pesos'],
    ['$1', 'un peso'],
    ['$21.000', 'veintiún mil pesos'],
    ['$101.000', 'ciento un mil pesos'],
    ['$101', 'ciento un pesos'],
    ['$100', 'cien pesos'],
    ['$1.000.000', 'un millón de pesos'],
    ['$2.000.000', 'dos millones de pesos'],
    ['$1.200.000', 'un millón doscientos mil pesos'],
    ['$9.800', 'nueve mil ochocientos pesos'],
    ['COP 9.800', 'nueve mil ochocientos pesos'],
    ['9.800 COP', 'nueve mil ochocientos pesos'],
    ['$9800', 'nueve mil ochocientos pesos'],
    ['$16.026', 'dieciséis mil veintiséis pesos'],
    ['$999.999.999.999', 'novecientos noventa y nueve mil novecientos noventa y nueve millones novecientos noventa y nueve mil novecientos noventa y nueve pesos'],
    ['$1.000.000.000', 'mil millones de pesos'],
    ['$21.000.000', 'veintiún millones de pesos'],
    ['$5.000 pesos', 'cinco mil pesos'],
    [
      'Hoy has vendido un total de $115.800 en 11 transacciones.',
      'Hoy has vendido un total de ciento quince mil ochocientos pesos en 11 transacciones.',
    ],
    ['**Café**: stock de 5\n- Pan: $2.500\n- Leche', 'Café: stock de 5. Pan: dos mil quinientos pesos. Leche'],
  ]
  let failed = 0
  for (const [input, expected] of cases) {
    const got = toSpeech(input)
    const ok = got === expected
    if (!ok) failed += 1
    console.log(`${ok ? 'OK  ' : 'FALLA'} ${JSON.stringify(input)} → ${JSON.stringify(got)}${ok ? '' : ` (esperado ${JSON.stringify(expected)})`}`)
  }
  console.log(failed ? `${failed} caso(s) fallaron` : `Todos los ${cases.length} casos pasaron`)
  return failed === 0
}
