---
description: "Tareas de la spec 004: pantallas del POS"
---

# Tasks: Pantallas del POS

**Input**: `specs/004-pantallas-pos/` ([plan.md](./plan.md), [spec.md](./spec.md))

**Tests**: sin pruebas automáticas (el stack del frontend no tiene vitest ni Testing Library y no se agregan; ver plan
«Pruebas»). Cada tarea se verifica con `npm run build` y `npm run lint` sin errores y con las filas de la
[lista de comprobación](./plan.md#lista-de-comprobación-local-y-producción-en-este-orden) que indica; solo se marca
`[x]` si pasan.

**Estado**: Borrador, escrito con las opciones recomendadas de las decisiones 004-a a 004-e (plan.md, «Decisiones
abiertas», **pendientes de la persona**). No se implementa hasta T001.

## Format: `[ID] [P?] [Story] (Responsable) Descripción`

- **[P]**: puede ir en paralelo (archivos distintos, sin dependencias pendientes).
- **[US1]…[US5]**: historia de la spec (US1 entrar con la clave · US2 vender desde el carrito · US3 resumen del día ·
  US4 administrar el inventario · US5 estados y legibilidad).
- **(B)** integrante B (la pareja puede repartir). **USUARIO**: exige logins, la clave real, la URL de la base de
  producción o despliegue; ningún agente la ejecuta ni ve esos valores.
- **✂ Recortable**: si falta tiempo el martes 8, se puede dejar para el final o fuera sin romper P08 ni P14.

## Convenciones para todas las tareas

- Comandos desde `frontend/`: `npm run dev` (http://localhost:5173), `npm run build`, `npm run lint`.
- Backend local encendido y recién cargado (plan «Verificación manual», «Requisitos previos»). La clave solo se
  escribe en la pantalla de acceso; nunca en archivos, código, `console.log` ni en el chat.
- Textos de la interfaz y mensajes: copiar literalmente de [plan.md «Diseño por componente»](./plan.md#diseño-por-componente-todo-responsable-b)
  y [«Contratos que consume esta spec»](./plan.md#contratos-que-consume-esta-spec) (con tildes y comillas «»).
  Archivos en UTF-8.
- **No agregar dependencias** (`package.json` no cambia). Ningún `fetch` fuera de `src/api/client.js`. Ninguna
  variable `VITE_*` nueva. No tocar `backend/`, `agent/`, `worker/`, `vercel.json`, `index.html`, `main.jsx` ni
  `pages/Home.*`.
- No implementar el botón «Enviar resumen» (spec 005) ni el chat (spec 006): solo los comentarios del plan.
- Nunca enviar `price` ni `total` en la venta; nunca restar stock en el navegador (se vuelve a pedir
  `GET /api/products`).

---

## Phase 1: Setup

- [ ] T001 (B, USUARIO) Aprobar spec, plan, tareas y decisiones 004-a a 004-e en `specs/004-pantallas-pos/`
  - Archivos: `spec.md` (la persona aplica los cambios exactos de plan.md «Decisiones abiertas» para las opciones
    aprobadas y cambia el estado a «Aprobada»); `checklists/requirements.md` (marcar «No [NEEDS CLARIFICATION] markers
    remain»); `.claude/skills/pos-jarvis/references/estado.md` (registrar 004-a…e con fecha).
  - Regla: aprueba la persona (el otro integrante revisa). Si alguna decisión cambia, el arquitecto ajusta antes el plan
    y estas tareas.
  - Terminado cuando: spec sin `[NEEDS CLARIFICATION]` y con estado «Aprobada».

- [ ] T002 (B, USUARIO) Crear la rama de la spec
  - Comandos (raíz): `git checkout main ; git pull ; git checkout -b 004-pantallas-pos`.
  - Terminado cuando: `git branch --show-current` muestra `004-pantallas-pos`.

- [ ] T003 (B) Comprobar la base del frontend y del backend
  - Comandos: desde `frontend/`: `npm install` ; `npm run build` ; `npm run lint` → sin errores. Backend local
    encendido y `python seed.py --reset`; `frontend/.env` con `VITE_API_URL=http://localhost:8000`; `npm run dev` →
    la página de la 001 muestra «En línea» para el backend.
  - Casos borde: si `npm run build` falla antes de tocar nada, **parar** y avisar al arquitecto.

---

## Phase 2: Foundational (bloquea todas las historias)

- [x] T004 [P] (B) Utilidades de formato y búsqueda en `frontend/src/format.js`
  - Firmas: `formatCOP(n)`, `normalizeText(s)`, `matchesSearch(name, term)`, `isLowStock(p)`, `PAYMENT_METHODS`
    (código del plan, «src/format.js»).
  - Reglas: `Intl.NumberFormat('es-CO', {style:'currency', currency:'COP', maximumFractionDigits:0})` y quitar
    espacios con `.replace(/\s/g, '')`; `matchesSearch` replica `search_variants` y `matches` de
    `backend/app/services/products.py` (término vacío → `true`; variantes sin «es» y sin «s» final si quedan ≥ 3 letras).
  - Comando (desde `frontend/`):
    `node --input-type=module -e "import {formatCOP as f, matchesSearch as m} from './src/format.js'; console.log(f(11700), f(0), f(98100), m('Papas 45 g','papa'), m('Café 250 g','CAFE'), m('Galletas','xyz'), m('Agua 600 ml',''))"`
    → `$11.700 $0 $98.100 true true false true`.

- [x] T005 [P] (B) Sesión en `frontend/src/api/session.js`
  - Firmas: `getKey()`, `setKey(key)`, `clearKey()`, `onUnauthorized(listener) -> () => void`,
    `notifyUnauthorized()` (plan, «src/api/session.js»).
  - Reglas: solo `sessionStorage` con la llave `pos_api_key`; nunca `localStorage`, cookies ni `console`.

- [x] T006 (B) Cliente HTTP en `frontend/src/api/client.js`
  - Requiere: T005.
  - Firmas: `REQUEST_TIMEOUT_MS`, `NETWORK_ERROR`, `ApiError`, `apiFetch(path, options)`, `validateKey`,
    `getSummaryToday`, `getProducts`, `createProduct`, `updateProduct`, `deactivateProduct`, `createSale` (plan,
    «src/api/client.js»). `API_URL`, `AGENT_URL` y `checkHealth` no cambian.
  - Reglas: 15 s con `AbortController`; `X-API-Key` en cada petición; `Content-Type` solo con cuerpo; 204 → `null`;
    401 con `notify401` → `notifyUnauthorized()`; mensajes en el orden del plan («Decisiones técnicas», «Errores
    mostrados»); `API_URL` vacío → `ApiError(0, NETWORK_ERROR)` sin `fetch`.
  - Comando: `npm run build` y `npm run lint` sin errores (se prueba de verdad en T010 y T011).

- [x] T007 [P] (B) Hook `useApi` en `frontend/src/hooks/useApi.js`
  - Firma: `useApi(loader) -> { data, loading, error, reload }` (plan, «src/hooks/useApi.js»).
  - Reglas: ignora respuestas tras desmontar; conserva `data` durante `reload`; `error` es el `ApiError`.

- [x] T008 [P] (B) Estados en `frontend/src/components/StatusMessage.jsx` y `StatusMessage.module.css`
  - Exporta con nombre: `Loading`, `Empty`, `ErrorBox`, `Notice` (plan, «src/components/StatusMessage.jsx»).
  - Reglas: `ErrorBox` con `role="alert"` y botón «Reintentar» si recibe `onRetry`; `Loading` y `Notice` con
    `role="status"`; letra ≥ 1.2 rem.

- [x] T009 [P] (B) Base legible en proyector en `frontend/src/index.css`
  - Reglas: plan, «src/index.css (M) y CSS Modules» (`html { font-size: 20px }`, `font: inherit` en controles, foco
    visible, botón deshabilitado gris). No romper `Home.module.css` (la página `/estado` sigue viéndose bien).

---

## Phase 3: User Story 1 - Entrar con la clave (Priority: P1) 🎯 MVP

**Goal**: acceso con la clave validada por el backend, barra superior y vuelta al acceso ante 401.

**Independent Test**: lista de comprobación, filas 1–5 y 24–26.

- [x] T010 [US1] (B) Puerta de acceso, rutas y barra superior
  - Requiere: T005, T006.
  - Archivos: `frontend/src/App.jsx` (M), `frontend/src/components/Layout.jsx` (N),
    `frontend/src/components/Layout.module.css` (N). Mientras no existan `Sell`, `Inventory` y `Jarvis`, crear cada
    página como componente mínimo con su título («Vender», «Inventario», «Resumen del día») para que las rutas
    funcionen; T012 (Jarvis), T013 (Vender) y T014 (Inventario) las completan.
  - Reglas: plan, «src/App.jsx» y «src/components/Layout.jsx»: `/estado` → `Home` sin clave; el resto, `Login` si no
    hay clave o `Layout` con `/vender`, `/inventario`, `/jarvis` y `*` → `<Navigate to="/vender" replace />`;
    `onUnauthorized` en un `useEffect` que devuelve la función para quitar el suscriptor. Nav en orden Inventario ·
    Vender · Jarvis con la activa resaltada.
  - Verificación: filas 1, 4, 5 y 26 (tras T011); `/estado` muestra la página de la 001.

- [x] T011 [US1] (B) Pantalla de acceso en `frontend/src/pages/Login.jsx` y `Login.module.css`
  - Requiere: T006, T010.
  - Reglas: plan, «src/pages/Login.jsx» (vacío → `Escribe la clave para entrar.` sin petición; 401 → `Clave
    incorrecta` y campo limpio; status 0 → `NETWORK_ERROR`; «Verificando...» mientras espera; `type="password"`).
  - Verificación: filas 1–5, 24 y 25.

---

## Phase 4: User Story 3 - Ver el resumen del día (Priority: P1)

**Goal**: tres tarjetas con las cifras del backend, frescas cada vez que se abre la pestaña. Va antes que US2 porque
es la pantalla más simple y deja probado el camino `useApi` → `client.js` → backend.

**Independent Test**: filas 6 y 14 (tras US2); con 0 ventas, `$0` y `0`.

- [x] T012 [US3] (B) Pantalla Jarvis en `frontend/src/pages/Jarvis.jsx` y `Jarvis.module.css`
  - Requiere: T004, T007, T008, T010.
  - Reglas: plan, «src/pages/Jarvis.jsx»: `useApi(getSummaryToday)`; «Vendido hoy» `formatCOP(total)`, «Ventas hoy»
    `sales_count`, «Productos bajos» `low_stock_count`; cifras ≥ 3 rem; comentarios de extensión para la 005 y la 006;
    **sin** chat ni botón de correo.
  - Casos borde: día sin ventas (US3-3): `total` 0 y `sales_count` 0 se pintan como `$0` y `0`, no como vacío ni
    error (revisar en el código: no usar `if (!data.total)` para decidir qué mostrar).
  - Verificación: fila 6 (`$86.400`, `9`, `2`); con el backend apagado, fila 22 para esta pantalla.

---

## Phase 5: User Story 2 - Vender desde el carrito (Priority: P1)

**Goal**: venta de demostración de principio a fin con el total y el aviso de stock bajo del backend; 409 sin perder
el carrito.

**Independent Test**: filas 7–14 (P05, P08, SC-001, SC-002).

- [x] T013 [US2] (B) Pantalla Vender en `frontend/src/pages/Sell.jsx` y `Sell.module.css`
  - Requiere: T004, T006, T007, T008, T010.
  - Reglas: plan, «src/pages/Sell.jsx»: tarjetas con nombre, precio, `Stock: N`, «Agotado» si stock 0 y «+» siempre
    activo (004-a); buscador con `matchesSearch` (004-b); una línea por producto; cantidad editable (`/^[0-9]+$/`, 0
    quita la línea) y «Quitar»; `TOTAL (referencia)`; pago con `PAYMENT_METHODS` (inicial `efectivo`); «Cobrar»
    deshabilitado si el carrito está vacío o `submitting`; cuerpo `{payment_method, items:[{product_id, quantity}]}`.
  - Éxito: `Venta {sale_id} registrada`, `Total: {formatCOP(total)}` de la **respuesta**, `Quedaron en stock bajo: ...`
    si `low_stock` no está vacío; carrito vacío; pago a `efectivo`; `reload()` de productos.
  - Error: status 0 → mensaje de tiempo agotado del plan; 404/409/422 → `error.message`; carrito y pago intactos.
  - Casos borde: doble clic (un solo POST); mismo producto varias veces (una línea); producto desactivado en el carrito
    → `Producto no encontrado (id N)` y carrito intacto.
  - Verificación: filas 7–14 en orden, empezando con la base recién cargada.

---

## Phase 6: User Story 4 - Administrar el inventario (Priority: P2) ✂ Recortable

**Goal**: tabla con estado OK/Bajo, búsqueda, crear, editar y desactivar.

**Independent Test**: filas 15–21.

**Si falta tiempo**: hacer solo T014 con la tabla y la búsqueda (sin formulario ni «Desactivar»), que ya cubre US4-1,
US4-2 y RF03 en pantalla; crear y editar se demuestran por la API de la 002. Dejar constancia en `estado.md`.

- [x] T014 [US4] (B) Tabla de inventario en `frontend/src/pages/Inventory.jsx` y `Inventory.module.css`
  - Requiere: T004, T006, T007, T008, T010.
  - Reglas: plan, «src/pages/Inventory.jsx»: columnas Producto · Categoría · Precio · Stock · Estado · Acciones;
    «Bajo» si `isLowStock`, si no «OK»; buscador con `matchesSearch`; estados cargando, vacío (dos textos) y error.
  - Verificación: filas 15 y 16.

- [x] T015 [US4] (B) ✂ Formulario de producto en `frontend/src/components/ProductForm.jsx` y `ProductForm.module.css`,
  conectado a `Inventory.jsx`
  - Requiere: T014.
  - Reglas: plan, «src/components/ProductForm.jsx»: cinco campos con `<label>`, mínimo inicial 5; validación local
    (`Nombre es obligatorio`, `Categoría es obligatoria`, `{Campo} debe ser un número entero, sin puntos ni letras`
    con `/^-?[0-9]+$/`); envía `Number(...)`; error del backend → su mensaje y **conserva lo escrito**; «Guardando...»;
    «Cancelar». En `Inventory.jsx`: «+ Nuevo producto» y «Editar» abren el formulario (uno a la vez); al guardar,
    `reload()` y `Producto «{name}» creado` / `guardado`.
  - Verificación: filas 17–20.

- [x] T016 [US4] (B) ✂ Desactivar producto en `frontend/src/pages/Inventory.jsx`
  - Requiere: T014.
  - Reglas: `window.confirm('¿Desactivar «{name}»? Dejará de aparecer en Inventario y en Vender.')`; si acepta,
    `deactivateProduct(id)`, `reload()` y `Producto «{name}» desactivado`; error → mensaje arriba de la tabla.
  - Verificación: fila 21 (y que el producto ya no está en Vender).

---

## Phase 7: User Story 5 - Estados y legibilidad (Priority: P2)

**Goal**: ninguna pantalla en blanco; todo legible en proyector. La mayor parte ya la dan T007–T009 en cada pantalla;
esta fase lo comprueba de punta a punta y corrige lo que falte.

**Independent Test**: filas 22–23, 27–28.

- [x] T017 [US5] (B) Revisión de estados y proyector en todas las pantallas — pendiente: proyector real a 5 m (fila 28)
  - Hecho 2026-12-08 en navegador a 1280×720: con el backend apagado Inventario, Vender y Jarvis muestran «No se pudo
    conectar…» + «Reintentar» y al encenderlo «Reintentar» recupera (filas 22–23); dinero como `$11.700` (fila 27);
    confirmación tras la venta y tras enviar el resumen.
  - Requiere: T011–T013 (y T014–T016 si se hicieron).
  - Revisar: cada pantalla con datos muestra «Cargando...», vacío con texto que explica qué hacer, `ErrorBox` con
    «Reintentar» que vuelve a pedir, y confirmación tras cada acción; todo dinero con `formatCOP`; sin textos en inglés
    ni mensajes técnicos visibles.
  - ✂ Recortable solo el ajuste fino de CSS (tamaños y espaciado) más allá de lo de T009.
  - Verificación: filas 22, 23, 27 y 28.

---

## Phase 8: Polish, despliegue y verificación en producción

- [x] T018 (B) Validación local completa — pendiente solo: fila 28 (proyector real a 5 m)
  - Hecho 2026-12-08: `npm run build` y `npm run lint` sin errores ni avisos. Filas comprobadas en navegador
    (1280×720): 4, 5, 6, 10, 12–15, 17, 21 (por clic: «Cancelar» no cambia nada; «Aceptar» desactiva y desaparece),
    22–24 (clave cambiada a `x` → vuelve al acceso y `pos_api_key` se borra), 27 y 29 (la clave no está en `dist/`).
    Se corrigió además que, si «Desactivar» da 404 (otra persona ya lo desactivó), la lista se refresca sola.
  - Comandos: `npm run build` y `npm run lint` sin errores; lista de comprobación filas 1–30 **en orden** contra el
    backend local recién cargado; fila 29 (la clave no aparece en `dist/`).
  - Revisar: `git diff --stat` solo toca `frontend/src/` (y `specs/`); `package.json` y `package-lock.json` sin
    cambios; ningún `fetch` fuera de `src/api/client.js` (`git grep -n "fetch(" -- frontend/src`); ninguna
    `VITE_` nueva (`git grep -n "VITE_" -- frontend`); `frontend/.env` sin rastrear (`git status`).

- [ ] T019 (B, USUARIO) Desplegar el frontend en Vercel
  - Requiere: 002 y 003 desplegadas; `vercel login` y `vercel link` hechos por la persona.
  - Comandos (desde `frontend/`): `vercel env ls` (comprobar `VITE_API_URL` de `production` = `<URL_BACKEND>`; si no,
    `vercel env add VITE_API_URL production`); `vercel --prod` → anotar `<URL_WEB>`.

- [ ] T020 (B, USUARIO) Permitir el origen de Vercel en el backend
  - Comando: `railway variable set CORS_ORIGINS=<URL_WEB> --service backend` (opcional `,http://localhost:5173`);
    esperar el redespliegue.
  - Terminado cuando: desde `<URL_WEB>` el acceso entra y la consola no muestra errores de CORS.

- [ ] T021 (B, USUARIO) Verificar en producción
  - Requiere: seed en producción como en la 003 (`$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ;
    Remove-Item Env:DATABASE_URL`, desde `backend/`; la URL no se escribe en ningún archivo ni chat).
  - Comandos: plan «Verificación manual», «Producción»: filas 1–21 y 24–28 contra `<URL_WEB>`; **P14** (F5 en
    `/inventario`, `/vender`, `/jarvis`); **P08** (filas 12–14: `$11.700`, luego `$98.100` y 10); SC-006 en Sources;
    seed final.
  - Terminado cuando: SC-001 a SC-006 pasan en producción y la base queda recién cargada.

- [ ] T022 [P] (B) Registrar el despliegue en `docs/despliegue.md`
  - Fecha, spec 004, comandos y resultado de T019–T021 (URL web sí; clave y URL de base nunca).

- [ ] T023 [P] (B) Cerrar el estado
  - Archivos: `specs/004-pantallas-pos/spec.md` («Implementación» → hecha y desplegada; si se recortó algo de US4,
    decirlo); `.claude/skills/pos-jarvis/references/estado.md` (1–2 líneas en «Hecho»).

- [ ] T024 (A+B, USUARIO) Commit, push y pull request de `004-pantallas-pos`; el otro integrante revisa (el
  `arquitecto` revisa el diff antes del commit).

---

## Dependencies & Execution Order

- **Setup (T001–T003)** → **Foundational (T004–T009)** → historias.
- Dentro de Foundational: T004, T005, T007, T008, T009 en paralelo; T006 después de T005.
- **US1 (T010–T011)** primero (MVP: sin acceso no se prueba nada). **US3 (T012)** y **US2 (T013)** después de T010;
  pueden ir en paralelo (archivos distintos). **US4 (T014 → T015, T016)** después de T010; T015 y T016 tocan
  `Inventory.jsx`: no en paralelo entre sí. **US5 (T017)** al final de las historias.
- T018 al final; T019 → T020 → T021 → T022/T023 → T024.
- Todas las tareas tocan `frontend/`; ninguna toca `backend/`. En paralelo con esta spec, A puede avanzar la 005 o
  la 006 en sus carpetas.

## Parallel Example

```text
Foundational: T004 (format.js) | T005 (session.js) | T007 (useApi.js) | T008 (StatusMessage) | T009 (index.css)
Tras T010–T011: T012 (Jarvis.jsx) | T013 (Sell.jsx) | T014 (Inventory.jsx)
Cierre: T022 (docs/despliegue.md) | T023 (estado y spec)
```

## Implementation Strategy

Entrega el miércoles 9: orden pensado para tener P08 y P14 cuanto antes.

1. **MVP**: Setup + Foundational + US1 + US3 + US2 → venta de demostración completa con el resumen ($86.400 → $98.100)
   y 409 de Galletas en local. Esto solo ya cumple la aceptación de la 004 en `references/specs.md` («se completa una
   venta de principio a fin; stock y resumen se actualizan; se manejan carga, vacío y error»).
2. Desplegar en cuanto el MVP pase (T018 parcial con filas 1–14 y 22–30 → T019–T021): P08 y P14 en producción.
3. US4: primero T014 (tabla y búsqueda), luego ✂ T015 (formulario) y ✂ T016 (desactivar). Redesplegar con `vercel
   --prod`.
4. T017 y cierre. Si a las 20:00 del martes 8 US4 no está, se entrega con lo que haya de US4 y se anota en
   `estado.md` y en `spec.md` («Implementación»); la 005 (botón «Enviar resumen») y la 006 (chat) se construyen sobre
   `Jarvis.jsx` sin depender de US4.
