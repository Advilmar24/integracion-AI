# Implementation Plan: Pantallas del POS

**Branch**: `004-pantallas-pos` (la crea la persona al empezar a implementar) | **Date**: 2026-12-08 |
**Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/004-pantallas-pos/spec.md`

**Estado**: Borrador. Escrito con la opción recomendada (A) de cada [decisión abierta](#decisiones-abiertas) 004-a a
004-e, **aprobadas por la persona el 2026-12-08** (opción A). Los cambios exactos de cada decisión ya se aplicaron en
`spec.md` y `checklists/requirements.md` (T001).

## Summary

Convertir el `frontend/` de la 001 (una sola página `Home` que mira `/health`) en el POS: pantalla de **acceso** que
valida la clave con `GET /api/summary/today` y la guarda en `sessionStorage`; barra superior «Mi Tienda POS» ·
Inventario · Vender · Jarvis; **Vender** (tarjetas, buscador, carrito, método de pago, «Cobrar» con `POST /api/sales`,
total y aviso de stock bajo devueltos por el backend, 409 sin perder el carrito); **Jarvis** (tres tarjetas del resumen
del día, sin chat ni botón de correo); **Inventario** (tabla con estado OK/Bajo, buscador, crear, editar, desactivar).
Un único cliente `fetch` con `X-API-Key`, tiempo de espera y vuelta al acceso ante cualquier 401; un hook `useApi`
y un componente `StatusMessage` dan a todas las pantallas los estados cargando, vacío, error con «Reintentar» y éxito.
Se conecta **directo al backend real** de la 002 y la 003 (ya implementado en local), sin respuestas simuladas (004-e).
Sin dependencias nuevas; se verifica con `npm run build`, `npm run lint` y una lista de comprobación en el navegador
(P08, P14, SC-001 a SC-006). Se despliega solo el frontend (Vercel) y se ajusta `CORS_ORIGINS` del backend.

## Technical Context

**Language/Version**: JavaScript (ES2022, JSX), Node 24 para las herramientas. Sin TypeScript en `frontend/`.

**Primary Dependencies**: las de `frontend/package.json`, sin cambios: `react` 19, `react-dom` 19, `react-router-dom` 7
(`BrowserRouter`, `Routes`, `Route`, `NavLink`, `Navigate`, `Outlet`); dev: `vite` 8, `@vitejs/plugin-react`,
`oxlint`. CSS Modules los trae Vite. APIs del navegador: `fetch`, `AbortController`, `sessionStorage`,
`Intl.NumberFormat`, `String.prototype.normalize`, `window.confirm`. **Ninguna nueva.**

**Storage**: ninguno propio. La clave en `sessionStorage` de la pestaña (004-c); el carrito en estado de React.

**Testing**: no hay vitest ni Testing Library en el stack y **no se agregan** (si se quisieran, sería una decisión
nueva de la persona, ver «Pruebas»). Verificación: `npm run build` sin errores, `npm run lint` sin errores y la
[lista de comprobación en el navegador](#verificación-manual) contra el backend local recién cargado con
`python seed.py --reset`, y después contra producción.

**Target Platform**: navegador de escritorio (Chrome o Edge) proyectado; Vercel.

**Project Type**: aplicación web; solo cambia `frontend/`. El backend **no** cambia.

**Performance Goals**: la venta de demostración de principio a fin en < 1 min (SC-001); cada pantalla muestra datos
en < 2 s con el backend activo.

**Constraints**: reglas de oro 1 (el total que vale es el del backend; el carrito no envía precios), 6 (nada en
`VITE_*` salvo URL; la clave nunca en el código) y 7 (pesos enteros); contratos **reales** del backend (abajo);
textos en español; legible en proyector; alcance de la 004 (sin chat, sin «Enviar resumen»).

**Scale/Scope**: 4 pantallas (acceso, Inventario, Vender, Jarvis), 6 rutas del backend, 6 productos de prueba.

**Base existente verificada** (leyendo el código, 2026-12-08):
- `frontend/`: `src/App.jsx` (`BrowserRouter` con `/` y `*` → `Home`), `src/pages/Home.jsx` + `Home.module.css`
  (estado de backend y agente con `checkHealth`, botón «Reintentar»), `src/api/client.js` (`API_URL`, `AGENT_URL`
  sin barra final, `checkHealth` con 8 s de espera), `src/index.css`, `src/main.jsx` (`StrictMode`), `vercel.json` con
  el rewrite a `/index.html` (P14 ya resuelto), `.env.example` con solo `VITE_API_URL` y `VITE_AGENT_URL`, scripts
  `dev`, `build`, `lint` (oxlint), `preview`.
- `backend/app/routers/products.py`, `sales.py`, `reports.py`, `schemas.py`, `errors.py`, `security.py`: contratos
  copiados en [Contratos que consume esta spec](#contratos-que-consume-esta-spec). CORS ya permite `GET, POST, PUT,
  DELETE` y los encabezados `Content-Type` y `X-API-Key` para `http://localhost:5173`.

## Constitution Check

*GATE: pasa antes del diseño y se revisó otra vez al terminarlo (sin cambios).*

| Principio | Cómo lo cumple este plan | Estado |
|---|---|---|
| I. Simplicidad | 4 pantallas, un cliente `fetch`, un hook y un componente de estados; sin dependencias, sin estado global, sin mocks (004-e), sin chat ni botón de correo (son de la 006 y la 005). Inventario (US4) marcado como recortable. | ✅ |
| II. Ninguna funcionalidad sin spec | Spec 004 con criterios; decisiones 004-a…e pendientes; no se implementa hasta T001. | ✅ (pendiente aprobación) |
| III. Capas y contratos | Solo consume las rutas reales de la 002/003; el carrito envía `product_id` y `quantity` (nunca precio ni total); el total mostrado tras cobrar es el de la respuesta 201. El estado «Bajo» de la tabla y el TOTAL de referencia son presentación, no se guardan. | ✅ |
| IV. Agente solo lee por API | No aplica (la 004 no toca el agente). `VITE_AGENT_URL` solo la usa la página de estado de la 001. | ✅ |
| V. Secretos fuera | `VITE_*` solo URL; la clave la escribe la persona en tiempo de ejecución, va en el encabezado `X-API-Key` y vive en `sessionStorage` de la pestaña (004-c); comprobación SC-006 sobre `dist/`. | ✅ (ver 004-c) |
| VI. Pruebas obligatorias | La 004 no toca la venta transaccional ni el agente (ya probados en 003/006); se verifica con build, lint y lista de comprobación manual. | ✅ |
| VII. Desplegar por CLI | `vercel --prod` y `railway variable set CORS_ORIGINS=...`; registro en `docs/despliegue.md`. | ✅ |
| VIII. Español | Todos los textos y mensajes en español; letra grande y alto contraste. | ✅ |

## Decisiones técnicas

Una línea por decisión, con su razón. Las que cambian comportamiento son las [decisiones abiertas](#decisiones-abiertas).

- **Puerta de acceso en `App.jsx`, no una ruta `/acceso`**: si no hay clave se pinta `Login` en cualquier ruta; al
  entrar, la persona queda en la ruta que pidió (recargar `/inventario` sin clave → acceso → `/inventario`).
- **Rutas**: `/vender`, `/inventario`, `/jarvis` dentro de `Layout`; `/` y cualquier otra → `<Navigate to="/vender"
  replace />`; `/estado` (página `Home` de la 001) fuera de la puerta (004-d).
- **Un solo `apiFetch`** en `src/api/client.js`: arma la URL con `API_URL`, agrega `X-API-Key` de `session.js`,
  `Content-Type: application/json` si hay cuerpo, espera máx. **15 s** (`AbortController`), lee `{"detail"}` y lanza
  `ApiError(status, message)`. Así los mensajes y el 401 se resuelven en un solo lugar.
- **401 global con un suscriptor** (`session.onUnauthorized`): `apiFetch` borra la clave y avisa; `App` escucha y
  vuelve a `Login`. Sin Context ni librería de estado.
- **`validateKey(key)` no dispara el 401 global**: la clave aún no está guardada; el acceso muestra «Clave incorrecta».
- **Errores mostrados** (en este orden): sin respuesta o tiempo agotado → `No se pudo conectar con el sistema. Revisa
  tu conexión e intenta de nuevo.` (status 0); `detail` de tipo texto → ese texto tal cual (el backend siempre da texto
  en español, incluido el 422, por 002-e); `detail` de otro tipo con 422 → `Revisa los datos del formulario`; otro →
  `Ocurrió un error inesperado (código N). Intenta de nuevo.`
- **Tiempo agotado al cobrar**: mensaje propio `No hubo respuesta del sistema. La venta pudo haberse guardado: revisa
  el resumen del día en Jarvis antes de volver a cobrar.` (caso límite de la spec); sin reintento automático.
- **El stock tras vender se refresca pidiendo otra vez `GET /api/products`**, no restando en el navegador: la cifra
  siempre es la de la base.
- **Estado «Bajo»/«OK» y «Agotado» calculados en el navegador** con `stock <= min_stock` y `stock === 0` sobre los datos
  del backend (misma regla que `low-stock`); no se usa `GET /api/products/low-stock` (la tabla ya trae todo) ni
  `GET /api/reports/top-products` (la spec 004 no lo muestra; lo usa la 006).
- **Buscador local** sobre la lista ya cargada, con la misma normalización que el backend (004-b): una sola petición,
  respuesta instantánea, sin estados de carga por letra.
- **Pesos**: `new Intl.NumberFormat('es-CO', {style:'currency', currency:'COP', maximumFractionDigits:0})` (regla de
  `references/frontend.md`) y se quita el espacio duro que agrega `Intl` (`$ 11.700` → `$11.700`), para que coincida con
  la spec. Comprobado en Node 24: la salida cruda es `"$ 11.700"`.
- **Carrito en el estado de `Sell`** (`useState`): no se guarda en `sessionStorage`; se pierde al cambiar de pestaña,
  aceptable porque la spec no pide conservarlo entre pestañas y queda vacío tras cada venta.
- **Cantidades del carrito**: `<input type="number" min="0" step="1">`; se acepta solo `/^[0-9]+$/`; 0 quita la línea;
  otro texto no cambia la cantidad. Sin tope por stock (004-a).
- **Formulario de producto con validación mínima**: nombre y categoría no vacíos (tras `trim`), precio, stock y mínimo
  deben cumplir `/^-?[0-9]+$/`; lo demás (precio 0, stock negativo, duplicado) lo decide el backend y se muestra su
  mensaje (US4-4). Se envía `Number(...)` porque el backend usa enteros estrictos (`"2000"` sería 422).
- **Desactivar con `window.confirm`**: confirmación nativa, sin modal propio.
- **`StrictMode` se queda**: en desarrollo los `useEffect` corren dos veces (dos `GET` iguales, inofensivo); las
  escrituras solo ocurren por clic.
- **Legible en proyector**: `html { font-size: 20px }`, botones e inputs ≥ 1.1 rem, cifras del resumen ≥ 3 rem, texto
  `#1a202c` sobre `#ffffff`/`#f4f6f8`, verde `#146c2e`, rojo `#b00020`, azul `#1a56db` (los colores de la 001).
- **Punto de extensión para la 005 y la 006**: comentarios en `Jarvis.jsx` donde irán el botón «Enviar resumen»
  (005) y el chat (006); nada implementado.

## Project Structure

### Documentation (this feature)

```text
specs/004-pantallas-pos/
├── spec.md                  # sin cambios; cambios propuestos en «Decisiones abiertas»
├── plan.md                  # este archivo (contratos, diseño y verificación manual incluidos)
├── checklists/requirements.md
└── tasks.md
```

### Source Code

Solo `frontend/`. **N** = nuevo, **M** = modificado (existe desde la 001).

```text
frontend/
├── index.html                    # sin cambios (lang="es", título «Mi Tienda POS»)
├── vercel.json                   # sin cambios (rewrite a /index.html, P14)
├── .env.example                  # sin cambios (solo URL)
└── src/
    ├── main.jsx                  # sin cambios
    ├── index.css                 # M: base legible en proyector (tamaño, colores, botones, inputs, tablas)
    ├── App.jsx                   # M: puerta de acceso + rutas
    ├── format.js                 # N: formatCOP, normalizeText, matchesSearch, isLowStock, PAYMENT_METHODS
    ├── api/
    │   ├── client.js             # M: + ApiError, apiFetch, validateKey y funciones por ruta (checkHealth sigue)
    │   └── session.js            # N: clave en sessionStorage + aviso de 401
    ├── hooks/
    │   └── useApi.js             # N: { data, loading, error, reload }
    ├── components/
    │   ├── Layout.jsx            # N: barra superior + <Outlet />
    │   ├── Layout.module.css     # N
    │   ├── StatusMessage.jsx     # N: Loading, Empty, ErrorBox (con «Reintentar»), Notice (éxito)
    │   ├── StatusMessage.module.css # N
    │   ├── ProductForm.jsx       # N: crear y editar producto
    │   └── ProductForm.module.css   # N
    └── pages/
        ├── Home.jsx              # sin cambios (queda en /estado, 004-d)
        ├── Home.module.css       # sin cambios
        ├── Login.jsx             # N: US1
        ├── Login.module.css      # N
        ├── Sell.jsx              # N: US2
        ├── Sell.module.css       # N
        ├── Jarvis.jsx            # N: US3
        ├── Jarvis.module.css     # N
        ├── Inventory.jsx         # N: US4
        └── Inventory.module.css  # N
```

**Structure Decision**: la de `references/frontend.md` (`pages/`, `components/`, `api/`, `hooks/`). Componentes en
PascalCase con `export default`; utilidades con exportaciones con nombre. Nombres de código en inglés; textos de la
interfaz en español. Ningún `fetch` fuera de `src/api/client.js`.

## Contratos que consume esta spec

Copiados del código real del backend (`backend/app/routers/*.py`, `schemas.py`, `errors.py`, `security.py`), que
coincide con [`references/api.md`](../../.claude/skills/pos-jarvis/references/api.md). Todas exigen `X-API-Key`. Errores
siempre como `{"detail": "texto en español"}`.

| Función en `client.js` | Método y ruta | Cuerpo enviado | Éxito | Errores que la pantalla muestra |
|---|---|---|---|---|
| `validateKey(key)` | GET `/api/summary/today` | — | 200 (se descarta el cuerpo) | 401 → «Clave incorrecta» |
| `getSummaryToday()` | GET `/api/summary/today` | — | 200 `{date, total, sales_count, low_stock_count, by_payment:{efectivo, tarjeta, transferencia}}` | 401 |
| `getProducts()` | GET `/api/products` | — | 200 `[{id, name, category, price, stock, min_stock, active}]` (solo activos, por `id`) | 401 |
| `createProduct(data)` | POST `/api/products` | `{name, category, price, stock, min_stock}` | 201 producto | 409, 422 |
| `updateProduct(id, data)` | PUT `/api/products/{id}` | los cinco campos (002-d, todos obligatorios) | 200 producto | 404, 409, 422 |
| `deactivateProduct(id)` | DELETE `/api/products/{id}` | — | 204 sin cuerpo (`apiFetch` devuelve `null`) | 404 |
| `createSale(payload)` | POST `/api/sales` | `{payment_method, items:[{product_id, quantity}]}` | 201 `{sale_id, total, created_at, low_stock:[{id, name, stock, min_stock}]}` | 404, 409, 422 |

Detalles del backend que el frontend debe respetar:
- **Enteros estrictos**: `price`, `stock`, `min_stock`, `product_id`, `quantity` deben ir como números JSON
  (`2000`, no `"2000"` ni `2000.5`) o el backend responde 422.
- `payment_method` en minúsculas: `"efectivo"`, `"tarjeta"`, `"transferencia"`. Etiquetas en pantalla: Efectivo,
  Tarjeta, Transferencia; valor inicial `"efectivo"`.
- `min_stock` es opcional al crear (el backend pone 5), pero el formulario siempre lo envía (valor inicial 5).
- La 201 de la venta no trae el detalle de líneas; `low_stock` solo trae productos **de esa venta** que quedaron con
  `stock <= min_stock`, por `id` (003-g).
- `created_at` viene en hora de Bogotá; la 004 no lo muestra.

Mensajes reales que se verán en pantalla (no se reescriben; el frontend muestra `detail` tal cual):

| Caso | Código | `detail` |
|---|---|---|
| Clave ausente o incorrecta | 401 | `Falta la clave o es incorrecta` (en el acceso se muestra «Clave incorrecta»; en otras pantallas se vuelve al acceso) |
| Nombre repetido (activo) | 409 | `Ya existe un producto con el nombre «Gaseosa 400 ml»` |
| Nombre repetido (inactivo) | 409 | `Ya existe un producto inactivo con el nombre «...»` |
| Precio 0 | 422 | `Datos inválidos: precio debe ser mayor que 0` |
| Stock negativo | 422 | `Datos inválidos: stock debe ser mayor o igual que 0` |
| Nombre vacío | 422 | `Datos inválidos: nombre no puede estar vacío` |
| Editar o desactivar producto inexistente/inactivo | 404 | `Producto no encontrado` |
| Venta con producto inexistente o desactivado | 404 | `Producto no encontrado (id 5)` (id del menor que falla, 003-e) |
| Venta sin stock suficiente | 409 | `Stock insuficiente: Galletas (disponible 5)` |

## Diseño por componente (todo responsable B)

### `src/format.js` (N)

```js
const COP = new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })
export const formatCOP = (n) => COP.format(n).replace(/\s/g, '')      // 11700 → "$11.700"; 0 → "$0"

// Igual que backend/app/services/products.py (002-a): sin tildes, sin mayúsculas, espacios colapsados.
export const normalizeText = (s) =>
  s.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().split(/\s+/).filter(Boolean).join(' ')

// Variantes: el término, sin "es" final (si quedan ≥ 3 letras) y sin "s" final (si quedan ≥ 3 letras).
export function matchesSearch(name, term) { /* término vacío → true; si no, alguna variante contenida en normalizeText(name) */ }

export const isLowStock = (p) => p.stock <= p.min_stock
export const PAYMENT_METHODS = [
  { value: 'efectivo', label: 'Efectivo' },
  { value: 'tarjeta', label: 'Tarjeta' },
  { value: 'transferencia', label: 'Transferencia' },
]
```

### `src/api/session.js` (N)

- `const STORAGE_KEY = 'pos_api_key'`.
- `getKey()` → `sessionStorage.getItem(STORAGE_KEY)` o `null`; `setKey(key)`; `clearKey()`.
- `onUnauthorized(listener)` → registra y devuelve la función para quitarlo; `notifyUnauthorized()` → `clearKey()` y
  llama a los suscriptores. Un `Set` en el módulo.
- Nunca `localStorage` (sobrevive al cierre de la pestaña, contradice US1-5) ni cookies.

### `src/api/client.js` (M)

Se conservan `API_URL`, `AGENT_URL` y `checkHealth` sin cambios. Se agrega:

```js
export const REQUEST_TIMEOUT_MS = 15000
export const NETWORK_ERROR = 'No se pudo conectar con el sistema. Revisa tu conexión e intenta de nuevo.'
export class ApiError extends Error { constructor(status, message) { super(message); this.status = status } }

// options: { method = 'GET', body, key = getKey(), notify401 = true }
export async function apiFetch(path, options = {}) {
  // 1. fetch(`${API_URL}${path}`, { method, headers: { 'X-API-Key': key, ...(body && {'Content-Type': 'application/json'}) },
  //    body: body && JSON.stringify(body), signal }) con AbortController a REQUEST_TIMEOUT_MS.
  // 2. Error de red o abort → throw new ApiError(0, NETWORK_ERROR).
  // 3. 204 → return null. 2xx → return await response.json().
  // 4. Si no: leer JSON (si falla, {}); 401 y notify401 → notifyUnauthorized().
  //    message = typeof detail === 'string' ? detail
  //            : status === 422 ? 'Revisa los datos del formulario'
  //            : `Ocurrió un error inesperado (código ${status}). Intenta de nuevo.`
  //    throw new ApiError(status, message)
}

export const validateKey = (key) => apiFetch('/api/summary/today', { key, notify401: false })
export const getSummaryToday = () => apiFetch('/api/summary/today')
export const getProducts = () => apiFetch('/api/products')
export const createProduct = (data) => apiFetch('/api/products', { method: 'POST', body: data })
export const updateProduct = (id, data) => apiFetch(`/api/products/${id}`, { method: 'PUT', body: data })
export const deactivateProduct = (id) => apiFetch(`/api/products/${id}`, { method: 'DELETE' })
export const createSale = (payload) => apiFetch('/api/sales', { method: 'POST', body: payload })
```

Si `API_URL` está vacío (falta `VITE_API_URL`), `apiFetch` lanza `ApiError(0, NETWORK_ERROR)` sin llamar a `fetch`.

### `src/hooks/useApi.js` (N)

`useApi(loader)` → `{ data, loading, error, reload }`. `loader` es una función estable (importada de `client.js`).
Al montar y en cada `reload()`: `loading = true`, `error = null`; al terminar guarda `data` o `error` (un `ApiError`).
Ignora respuestas que llegan después de desmontar (bandera `active` en el efecto). Durante un `reload` conserva el
`data` anterior (las tarjetas no parpadean tras vender).

### `src/components/StatusMessage.jsx` (N)

Exporta con nombre:
- `Loading({ text = 'Cargando...' })` → `<p role="status">`.
- `Empty({ children })` → mensaje gris grande.
- `ErrorBox({ message, onRetry })` → `<div role="alert">` con el mensaje y botón «Reintentar» si hay `onRetry`.
- `Notice({ children })` → confirmación verde (`role="status"`).

### `src/components/Layout.jsx` (N)

`<header>` con «Mi Tienda POS» (texto, no enlace) y `<nav>` con `NavLink` a `/inventario` «Inventario», `/vender`
«Vender», `/jarvis` «Jarvis» (en ese orden; la activa resaltada con la clase de `isActive`). Debajo `<main><Outlet
/></main>`. Sin botón de salir (supuesto de la spec).

### `src/App.jsx` (M)

```jsx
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
// PosRoutes: <Routes><Route element={<Layout />}> /vender → Sell, /inventario → Inventory, /jarvis → Jarvis,
//            * → <Navigate to="/vender" replace /> </Route></Routes>
```

### `src/pages/Login.jsx` (N) — US1

- Título «Mi Tienda POS», `<form>` con `<label>` «Clave de administrador», `<input type="password"
  autoComplete="current-password">` y botón «Entrar».
- Al enviar: `trim` vacío → `Escribe la clave para entrar.` sin llamar al backend (US1-3). Si no, botón deshabilitado
  con «Verificando...», `validateKey(clave)`:
  - éxito → `setKey(clave)` y `onSuccess()`;
  - `ApiError` 401 → `Clave incorrecta`, se limpia el campo (US1-2);
  - status 0 → `NETWORK_ERROR` (no es «Clave incorrecta»; se puede volver a pulsar «Entrar»);
  - otro → `error.message`.
- La clave no se escribe en `console`, URL ni en ningún otro almacenamiento.

### `src/pages/Jarvis.jsx` (N) — US3

- `useApi(getSummaryToday)`; se monta cada vez que se abre la pestaña → cifras frescas (US3-2, FR-011).
- Título «Resumen del día» y, si hay datos, subtítulo con `data.date`.
- Tres tarjetas grandes: «Vendido hoy» `formatCOP(data.total)`, «Ventas hoy» `data.sales_count`, «Productos bajos»
  `data.low_stock_count`. Con 0 ventas muestra `$0` y `0` (US3-3), no un mensaje de vacío.
- Cargando sin datos → `Loading`; error → `ErrorBox` con `reload`.
- Comentarios: `{/* Spec 005: botón «Enviar resumen» aquí */}` y `{/* Spec 006: chat con Jarvis aquí */}`.

### `src/pages/Sell.jsx` (N) — US2

Estado: `useApi(getProducts)`; `search`; `cart` (`[{ product_id, name, price, quantity }]`); `payment = 'efectivo'`;
`submitting`; `result` (`{ sale_id, total, low_stock }` o `null`); `saleError` (texto o `null`).

- **Columna de productos**: buscador «Buscar producto...»; tarjetas de `products.filter(p => matchesSearch(p.name,
  search))` con nombre, `formatCOP(price)`, `Stock: N` y botón «+» (`aria-label="Agregar {nombre}"`). Con `stock === 0`
  la tarjeta muestra «Agotado» y el «+» sigue activo (004-a). Sin resultados → `Empty` «No hay productos con ese
  nombre»; catálogo vacío → `Empty` «No hay productos activos. Créalos en Inventario.»
- **Carrito**: «+» suma 1 a la línea existente o crea una (US2-3, una línea por producto). Cada línea: nombre,
  cantidad editable, `formatCOP(price × quantity)` y botón «Quitar». `TOTAL (referencia)` = suma de subtotales.
  Selector de pago con `PAYMENT_METHODS`. Carrito vacío → texto `Agrega productos para empezar una venta` y «Cobrar»
  deshabilitado (US2-7). Agregar o cambiar algo borra `result` y `saleError`.
- **Cobrar**: si `submitting` no hace nada; `submitting = true` (botón deshabilitado con «Cobrando...», evita doble
  venta); `createSale({ payment_method: payment, items: cart.map(({product_id, quantity}) => ({product_id, quantity}))
  })`:
  - éxito → `result = respuesta`, `cart = []`, `payment = 'efectivo'`, `reload()` de productos (FR-008). Se muestra
    `Notice`: `Venta {sale_id} registrada` y `Total: {formatCOP(total)}` en letra grande; si `low_stock` no está vacío,
    debajo `Quedaron en stock bajo: Papas 45 g (5)` (nombres y stock separados por coma, FR-010).
  - `ApiError` 0 → mensaje de tiempo agotado de [Decisiones técnicas](#decisiones-técnicas); carrito intacto.
  - otro (404, 409, 422) → `saleError = error.message`; carrito y pago intactos (US2-6, FR-009). El 401 ya lo maneja
    `apiFetch`.
  - siempre → `submitting = false`.
- Error al cargar productos → `ErrorBox` con `reload` (el carrito no se pierde).

### `src/pages/Inventory.jsx` (N) — US4

- `useApi(getProducts)`; buscador «Buscar producto...» con `matchesSearch`; botón «+ Nuevo producto».
- Tabla con encabezados Producto · Categoría · Precio · Stock · Estado · Acciones. Estado: «Bajo» (rojo, negrita) si
  `isLowStock`, si no «OK» (verde). Acciones: «Editar», «Desactivar».
- «+ Nuevo producto» o «Editar» abre `ProductForm` arriba de la tabla (solo uno a la vez). Al guardar con éxito: cierra
  el formulario, `reload()` y `Notice` `Producto «{name}» creado` / `Producto «{name}» guardado`.
- «Desactivar»: `window.confirm('¿Desactivar «{name}»? Dejará de aparecer en Inventario y en Vender.')`; si acepta,
  `deactivateProduct(id)` → `reload()` y `Notice` `Producto «{name}» desactivado`; error → mensaje arriba de la tabla.
- Estados: cargando, `Empty` «No hay productos con ese nombre» (búsqueda) o «No hay productos. Crea el primero con
  «+ Nuevo producto».», `ErrorBox` con `reload`.

### `src/components/ProductForm.jsx` (N)

Props: `initial` (producto o `null`), `onSaved(producto)`, `onCancel()`.
- Campos (con `<label>`): Nombre, Categoría, Precio, Stock, Stock mínimo. Valores iniciales: los del producto, o vacíos
  con Stock mínimo `5`. Inputs de texto (`inputMode="numeric"` en los números) para que el usuario vea lo que escribió.
- Validación al guardar, antes de enviar (mensaje junto al formulario, nada se envía):
  `Nombre es obligatorio` / `Categoría es obligatoria` (vacío tras `trim`);
  `{Campo} debe ser un número entero, sin puntos ni letras` si no cumple `/^-?[0-9]+$/`.
- Envía `{ name: name.trim(), category: category.trim(), price: Number(price), stock: Number(stock),
  min_stock: Number(minStock) }` con `createProduct` o `updateProduct(initial.id, ...)`. Botón «Guardar»
  deshabilitado con «Guardando...» mientras espera.
- Error del backend → muestra `error.message` y **conserva lo escrito** (US4-4). Botón «Cancelar» cierra sin enviar.

### `src/index.css` (M) y CSS Modules

`index.css`: `html { font-size: 20px }`, `body` con los colores de la 001, `button, input, select { font: inherit }`,
foco visible (`outline: 3px solid #1a56db`), botones con padding ≥ `0.5rem 1rem`, `button:disabled` gris con
`cursor: not-allowed`. Cada página o componente usa su `*.module.css` para su disposición (Vender: dos columnas,
productos a la izquierda y carrito a la derecha, en escritorio). Sin diseño para celular (supuesto de la spec).

## Variables por entorno

Sin variables nuevas. `VITE_API_URL` (URL del backend) y `VITE_AGENT_URL` (URL del agente, solo para `/estado`), en
`frontend/.env` local (ignorado por Git) y en Vercel (`production`). Nunca `VITE_API_KEY` ni nada parecido. En el
backend, `CORS_ORIGINS` debe incluir la URL de Vercel (ya está en `references/despliegue.md`).

## Pruebas

La 004 no tiene pruebas automáticas: el stack del frontend no incluye vitest ni Testing Library y la constitution
(VI) solo las exige para la venta transaccional (003, ya probada con pytest) y las herramientas del agente (006).
**No se agregan dependencias.** Si la persona quisiera pruebas de componentes, sería una decisión nueva (añadir
`vitest`, `@testing-library/react` y `jsdom` como `devDependencies`) con su costo de tiempo; este plan **no** la da por
hecha.

Cada tarea se da por terminada cuando:
1. `npm run build` termina sin errores (desde `frontend/`).
2. `npm run lint` (oxlint) termina sin errores.
3. Pasan las filas de la [lista de comprobación](#verificación-manual) que le corresponden.

## Verificación manual

En Chrome o Edge, con DevTools abierto (pestañas Consola y Red). Las filas que venden cambian los datos: **respetar el
orden**.

### Requisitos previos

- Backend local: `docker start pos-db` ; desde `backend/`: `.venv\Scripts\Activate.ps1` ;
  `uvicorn app.main:app --reload --port 8000`; en otra terminal `python seed.py --reset` →
  `Base de datos reiniciada: 6 productos y 9 ventas cargados.`
- `frontend/.env` con `VITE_API_URL=http://localhost:8000` (copiado de `.env.example`); `npm run dev` →
  http://localhost:5173.
- La clave: la de `backend/.env`, escrita solo en la pantalla de acceso (nunca en el chat ni en archivos).

### Lista de comprobación (local y producción), en este orden

| # | Acción | Esperado | Criterio |
|---|---|---|---|
| 1 | Abrir `/vender` en una pestaña nueva | Pantalla de acceso, sin barra superior | US1 |
| 2 | Pulsar «Entrar» con el campo vacío | `Escribe la clave para entrar.`; en Red no hay petición | US1-3 |
| 3 | Escribir `clave-mala` y «Entrar» | `Clave incorrecta`; sigue en el acceso; en Red un 401 | US1-2 |
| 4 | Escribir la clave correcta | Barra «Mi Tienda POS» · Inventario · Vender · Jarvis; queda en Vender | US1-1, FR-003 |
| 5 | Recargar (F5) en `/vender` | Sigue dentro, sin pedir la clave | US1-5, P14 local |
| 6 | Pestaña Jarvis | `$86.400`, `9`, `2` | US3-1, P07 |
| 7 | Vender: 6 tarjetas con nombre, precio, stock y «+»; carrito vacío con «Agrega productos para empezar una venta» y «Cobrar» deshabilitado | Tal cual | US2-1, US2-7 |
| 8 | Buscar `GALLE` y luego `papa` | Solo Galletas; solo Papas 45 g | US2-2, 004-b |
| 9 | Buscar `xyz` | «No hay productos con ese nombre» | US5-2 |
| 10 | Agregar Galletas 10 veces (o 1 vez y cantidad 10) y «Cobrar» | `Stock insuficiente: Galletas (disponible 5)`; carrito con 10 Galletas intacto; tarjeta sigue en stock 5 | US2-6, SC-002, P05 |
| 11 | Cantidad de Galletas en 0 | La línea desaparece; carrito vacío | US2-3 |
| 12 | Agregar 2 × Gaseosa 400 ml (dos clics en «+»), 1 × Papas 45 g, 3 × Chocolatina; Efectivo | 3 líneas; subtotales `$5.000`, `$2.200`, `$4.500`; `TOTAL (referencia) $11.700` | US2-3 |
| 13 | «Cobrar» (doble clic rápido) | Un solo POST en Red; `Venta 10 registrada`, `Total: $11.700`, `Quedaron en stock bajo: Papas 45 g (5)`; carrito vacío; tarjetas Gaseosa 22, Papas 5, Chocolatina 37 | US2-4, US2-5, FR-010, P08 |
| 14 | Pestaña Jarvis (sin F5) | `$98.100`, `10`, `2` | US3-2, SC-001, P08 |
| 15 | Inventario | Tabla Producto · Categoría · Precio · Stock · Estado; Papas 45 g y Galletas «Bajo», el resto «OK» | US4-1 |
| 16 | Buscar `cafe` | Solo Café 250 g | US4-2 |
| 17 | «+ Nuevo producto»: Jugo 300 ml · Bebidas · 2000 · 20 · 5 → «Guardar» | `Producto «Jugo 300 ml» creado`; fila con «OK» | US4-3 |
| 18 | Nuevo con nombre `gaseosa 400 ml` | `Ya existe un producto con el nombre «Gaseosa 400 ml»`; el formulario conserva lo escrito | US4-4 |
| 19 | Mismo formulario: precio `0`; luego stock `-1`; luego precio `2.000` | `Datos inválidos: precio debe ser mayor que 0`; `Datos inválidos: stock debe ser mayor o igual que 0`; `Precio debe ser un número entero, sin puntos ni letras` (sin petición en Red) | US4-4, caso límite |
| 20 | Editar Jugo 300 ml: precio 2200 → «Guardar»; luego stock 3 | Precio `$2.200`; estado «Bajo» | US4-5 |
| 21 | «Desactivar» Jugo 300 ml → «Cancelar»; luego «Desactivar» → «Aceptar» | Primero nada cambia; después `Producto «Jugo 300 ml» desactivado`, desaparece de Inventario y de Vender | US4-6 |
| 22 | Detener el backend (Ctrl+C en uvicorn) y abrir Inventario, Vender y Jarvis | En las tres: «Cargando...» y luego `No se pudo conectar con el sistema...` con «Reintentar»; ninguna en blanco | US5-1, US5-3, SC-004 |
| 23 | Encender el backend y pulsar «Reintentar» en cada una | Cargan los datos | US5-3 |
| 24 | DevTools → Application → Session Storage: cambiar `pos_api_key` a `x` y abrir Jarvis | Vuelve al acceso; `pos_api_key` ya no existe | US1-4, FR-002 |
| 25 | Entrar, cerrar la pestaña y abrir la URL en otra | Pide la clave otra vez | US1-5 |
| 26 | Abrir `/ruta-que-no-existe` estando dentro | Redirige a `/vender` | — |
| 27 | Todo dinero visto | Formato `$11.700`, sin decimales | US5-5, FR-013 |
| 28 | Proyector o pantalla a 1280×720 con zoom 100 %: leer resumen y TOTAL desde 5 m | Se leen | SC-005, FR-014 |
| 29 | `npm run build` y, sin escribir la clave en archivos, `$k = Read-Host "Clave" -AsSecureString` → `Select-String -Path dist\assets\*.js -SimpleMatch -Pattern ([Net.NetworkCredential]::new('', $k).Password)` | Sin coincidencias | SC-006, FR-017 |
| 30 | `python seed.py --reset` (deja los datos de la demo) | Mensaje del seed | — |

### Producción (USUARIO)

Mismas filas 1–28 contra `<URL_WEB>` de Vercel, después de `python seed.py --reset` en la base de producción (como en
la 003, la URL pública de la base no se escribe en ningún archivo). Además:
- **P14**: recargar (F5) en `<URL_WEB>/inventario`, `<URL_WEB>/vender` y `<URL_WEB>/jarvis` → abre la pantalla (si no
  hay clave, el acceso), nunca un 404 de Vercel (SC-003).
- Fila 22 en producción: no se apaga Railway; basta comprobarla en local.
- SC-006 en producción: abrir `<URL_WEB>` → DevTools → Sources, buscar la clave en los `.js` → sin resultados.
- Al terminar, `python seed.py --reset` en producción.

## Despliegue (solo lo que cambia)

Requiere la 002 y la 003 desplegadas en Railway.

1. **USUARIO** — desde `frontend/`: `vercel env ls` → `VITE_API_URL` de `production` apunta a `<URL_BACKEND>` (si no,
   `vercel env add VITE_API_URL production`); `vercel --prod` → anotar `<URL_WEB>`.
2. **USUARIO** — `railway variable set CORS_ORIGINS=<URL_WEB> --service backend` (si aún no está; se puede agregar
   `,http://localhost:5173` para seguir probando en local) y esperar el redespliegue; desde `<URL_WEB>`, Red sin errores
   de CORS.
3. **USUARIO** — [Verificación manual](#verificación-manual), «Producción».
4. **B** — registrar en `docs/despliegue.md` fecha, comandos, `<URL_WEB>` y resultado, sin clave.

No cambian backend (salvo la variable `CORS_ORIGINS`), agent ni Worker.

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Doble venta por doble clic | `submitting` deshabilita «Cobrar» y `onCobrar` sale si ya está enviando; fila 13. |
| Venta guardada pero sin respuesta (red o tiempo agotado) | Mensaje que pide revisar el resumen antes de reintentar; sin reintento automático. |
| Clave expuesta en el código publicado | `VITE_*` solo URL; la clave solo en `sessionStorage`; fila 29 sobre `dist/` y SC-006 en producción. |
| Error de CORS en producción (pantallas en error) | Paso 2 del despliegue; CORS ya permite `X-API-Key`, `PUT` y `DELETE`. |
| Backend en Railway lento al despertar | Espera de 15 s, «Cargando...» y «Reintentar»; abrir la app 5 min antes de presentar. |
| El backend responde `"2000"` como 422 por enteros estrictos | El formulario envía `Number(...)` tras validar `/^-?[0-9]+$/`. |
| Recargar una ruta da 404 en Vercel | `vercel.json` de la 001 (ya existe); comprobación P14. |
| Búsqueda distinta a la del backend y Jarvis | `matchesSearch` replica 002-a (tildes, mayúsculas, «s»/«es» final). |
| Falta de tiempo el martes | Orden US1 → US3 → US2 → US4; US4 y el pulido de US5 son recortables (ver tasks.md, «Implementation Strategy»). |

## Decisiones abiertas

**Aprobadas por la persona el 2026-12-08, con la opción A (recomendada) en las cinco (004-a a 004-e).** Los cambios
exactos a `spec.md` y `checklists/requirements.md` ya se aplicaron en T001.

### 004-a — ¿El carrito limita la cantidad al stock mostrado? (resuelve el `[NEEDS CLARIFICATION]`)
- **A (recomendada)**: no se limita. La tarjeta con stock 0 dice «Agotado» pero el «+» sigue activo, y la cantidad se
  puede subir por encima del stock; el backend decide con 409 y la pantalla muestra su mensaje. Permite demostrar P05
  (10 Galletas con stock 5) desde la interfaz y la regla vive en un solo lugar (regla de oro 1).
- B: deshabilitar «+» al llegar al stock mostrado (P05 solo se demostraría por la API; dos lugares con la regla).
- **Cambio exacto propuesto en spec.md**: el caso límite «Producto con stock 0: su tarjeta lo muestra como «Agotado»
  [NEEDS CLARIFICATION: ...]» → «Producto con stock 0: su tarjeta lo muestra como «Agotado». La pantalla no impide
  agregar más unidades que el stock mostrado: el sistema decide y, si no alcanza, se muestra su mensaje y el carrito
  se conserva (así se demuestra P05 desde la interfaz).» En `checklists/requirements.md`, marcar «No [NEEDS
  CLARIFICATION] markers remain» y cambiar la nota correspondiente a «Resuelta con la decisión 004-a».

### 004-b — Cómo busca el buscador de Vender e Inventario
- **A (recomendada)**: filtra en el navegador sobre la lista ya cargada, con las mismas reglas que el backend (002-a):
  sin distinguir mayúsculas **ni tildes** y tolerando una «s»/«es» final («papa» encuentra «Papas 45 g», «cafe»
  encuentra «Café 250 g»). Una sola petición, respuesta instantánea y el mismo resultado que daría Jarvis.
- B: llamar a `GET /api/products?name=` en cada búsqueda (con espera entre teclas): búsqueda idéntica por
  construcción, pero una petición por búsqueda, estados de carga y más código.
- **Cambio exacto propuesto en spec.md**: US2, escenario 2 → «... **Then** solo quedan los productos que lo
  contienen, sin distinguir mayúsculas ni tildes (con la misma tolerancia que la búsqueda de la spec 002).» y US4,
  escenario 2 → «... **Then** la tabla se filtra por nombre con las mismas reglas.»

### 004-c — Dónde vive la clave en el navegador (RNF02 / regla de oro 6)
- La regla de oro 6 y la constitution V dicen «secretos fuera del navegador», pero US1-5 exige que la sesión
  sobreviva a una recarga, lo que obliga a guardar la clave en la pestaña.
- **A (recomendada)**: la clave **nunca** está en el código ni en `VITE_*`; la escribe el administrador en el acceso,
  viaja solo en el encabezado `X-API-Key` y se guarda en `sessionStorage` (se borra al cerrar la pestaña; nunca
  `localStorage` ni cookies; se borra ante cualquier 401). Es lo que ya dice `references/frontend.md` y cumple US1-5.
  La regla 6 se interpreta como «ningún secreto en el repositorio ni en el código que se publica».
- B: guardarla solo en memoria (variable de React): más estricto, pero recargar la página pide la clave otra vez y hay
  que cambiar US1-5.
- **Cambio exacto propuesto en spec.md** (aclaratorio): agregar a «Assumptions» la viñeta «La clave no forma parte del
  código publicado: la escribe el administrador en el acceso y la aplicación la guarda solo en el almacenamiento de
  esa pestaña, que el navegador borra al cerrarla. Esto es compatible con la regla de no tener secretos en el
  navegador, que se refiere al código y a la configuración publicados.» Sin cambio en la constitution.

### 004-d — Qué pasa con la página de estado de la 001 (`Home`)
- **A (recomendada)**: se conserva tal cual en la ruta `/estado`, fuera del acceso y fuera de la barra (no pide clave:
  solo llama a `/health`). Sirve el día de la demo para despertar y comprobar backend y agente. `/` pasa a redirigir a
  `/vender`.
- B: borrar `Home.jsx` y su CSS (menos archivos; se pierde la comprobación rápida y el criterio de la 001 ya no se
  podría mostrar en la web).
- **Cambio exacto propuesto en spec.md**: agregar a «Assumptions» la viñeta «La página de estado de los servicios de
  la spec 001 se conserva en una dirección aparte, sin clave y fuera de la barra superior; la dirección principal
  abre Vender.»

### 004-e — Respuestas simuladas (FR-016)
- El backend de la 002 y la 003 ya está implementado en local con los contratos de `api.md`, así que simular
  respuestas solo agrega código que luego se borra.
- **A (recomendada)**: no implementar simulación; la 004 se conecta directo al backend local (y luego al desplegado).
  FR-016 queda cumplido de hecho (la app solo depende de `VITE_API_URL`).
- B: un modo simulado con datos de `modelo-datos.md` activado por una variable (más código y una ruta más que probar).
- **Cambio exacto propuesto en spec.md**: FR-016 → «La aplicación MUST conectarse al sistema solo a través de las
  direcciones configuradas y de los contratos de `references/api.md`; MAY usar respuestas simuladas con esas mismas
  formas si el sistema aún no estuviera disponible.» y en «Assumptions», la primera viñeta → «Las specs 002 y 003
  entregan los endpoints de `references/api.md` (ya implementados en local al planear la 004), así que la 004 se
  conecta directamente al sistema.»

## Complexity Tracking

Sin violaciones de la constitution que justificar (004-c documenta la interpretación de la regla 6).
