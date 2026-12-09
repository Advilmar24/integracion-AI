# Feature Specification: Ventas

**Feature Branch**: `003-ventas`

**Created**: 2026-12-07

**Status**: Aprobada (T001). Decisiones 003-a a 003-i aprobadas el 2026-12-08 (ver plan.md); código fusionado en `main` (PR #1).

**Input**: User description: "Como administrador quiero registrar ventas de varios productos que descuenten inventario
y consultar el resumen del día y lo más vendido."

**Responsables**: A · **Depende de**: 002

**Implementación**: ✅ Código y pruebas locales (2026-12-08) · ⬜ Despliegue

## User Scenarios & Testing *(mandatory)*

Todos los escenarios con cifras parten de la base de prueba recién cargada con reinicio (6 productos y 9 ventas del
día, ver `references/modelo-datos.md`) y usan la clave correcta.

### User Story 1 - Registrar una venta que descuenta inventario (Priority: P1)

El administrador registra una venta con uno o varios productos, sus cantidades y el método de pago. El sistema toma los
precios del catálogo, calcula el total, descuenta el stock y devuelve el total y los productos que quedaron en stock
bajo.

**Why this priority**: Es el corazón del punto de venta (E1) y la prueba P04 y P08 de la entrega.

**Independent Test**: Se vende 2 × Gaseosa 400 ml y el stock baja de 24 a 22.

**Acceptance Scenarios**:

1. **Given** Gaseosa 400 ml con stock 24, **When** se venden 2 unidades en efectivo, **Then** responde 201 con total
   5000 y el stock de Gaseosa 400 ml queda en 22 (P04).
2. **Given** la base de prueba, **When** se registra la venta de demostración (2 × Gaseosa 400 ml, 1 × Papas 45 g,
   3 × Chocolatina, en efectivo), **Then** responde 201 con número de venta, total 11700, fecha y hora de Colombia, y
   en stock bajo «Papas 45 g» con stock 5 y mínimo 8; los stocks quedan Gaseosa 22, Papas 5 y Chocolatina 37 (P08).
3. **Given** una venta registrada, **When** se consultan sus líneas, **Then** cada una conserva el precio unitario del
   momento de la venta y su subtotal, aunque después cambie el precio del producto.
4. **Given** una venta que incluye el mismo producto en dos líneas (1 + 1 Gaseosa 400 ml), **When** se registra,
   **Then** se trata como 2 unidades: total 5000 y stock 22.
5. **Given** la clave correcta, **When** se envía una venta con precios o un total calculados por el cliente, **Then**
   el sistema los ignora y usa los precios del catálogo.

---

### User Story 2 - Rechazar una venta sin cambiar nada si falta stock (Priority: P1)

Si algún producto de la venta no tiene stock suficiente, el sistema rechaza la venta completa, explica qué producto
falta y deja el inventario y las ventas exactamente como estaban.

**Why this priority**: Es la regla de oro «una venta = una transacción» y las pruebas P05 y P06. Un inventario
inconsistente arruina la demostración.

**Independent Test**: Se intenta vender 10 Galletas con stock 5; se recibe un rechazo y el stock sigue en 5.

**Acceptance Scenarios**:

1. **Given** Galletas con stock 5, **When** se intenta vender 10 unidades, **Then** responde 409 con el mensaje
   «Stock insuficiente: Galletas (disponible 5)», el stock de Galletas sigue en 5 y el día sigue en $86.400 y 9 ventas
   (P05).
2. **Given** la base de prueba, **When** se intenta una venta mixta de 2 × Gaseosa 400 ml y 10 × Galletas, **Then**
   responde 409, Gaseosa 400 ml sigue en 24, Galletas sigue en 5 y no se guarda ninguna venta ni línea (P06).
3. **Given** Galletas con stock 5, **When** se envía una venta con dos líneas de Galletas de 3 unidades cada una,
   **Then** responde 409 (se suman 6) y nada cambia.
4. **Given** la base de prueba, **When** se vende un producto que no existe o está desactivado, **Then** responde 404 y
   nada cambia.
5. **Given** la base de prueba, **When** se envía una venta con carrito vacío, cantidad 0 o negativa, o un método de
   pago distinto de efectivo, tarjeta o transferencia, **Then** responde 422 y nada cambia.
6. **Given** el rechazo 409, **When** se reintenta la misma venta con una cantidad disponible, **Then** se registra
   normalmente.

---

### User Story 3 - Consultar el resumen del día (Priority: P1)

El administrador consulta cuánto se ha vendido hoy, cuántas ventas hubo, cuánto por cada método de pago y cuántos
productos están en stock bajo. «Hoy» es el día calendario de Colombia.

**Why this priority**: Es la prueba P07 y P08, alimenta la pantalla de resumen (004), el correo de resumen (005) y a
Jarvis (006).

**Independent Test**: Tras cargar los datos de prueba, el resumen dice $86.400 y 9 ventas.

**Acceptance Scenarios**:

1. **Given** la base de prueba recién cargada, **When** se consulta el resumen del día, **Then** devuelve la fecha de
   hoy en Colombia, total 86400, 9 ventas, 2 productos en stock bajo y por método de pago efectivo 48100, tarjeta
   16100 y transferencia 22200 (P07).
2. **Given** la venta de demostración registrada, **When** se consulta el resumen, **Then** devuelve total 98100 y
   10 ventas, con efectivo 59800, tarjeta 16100, transferencia 22200 y 2 productos en stock bajo (P08).
3. **Given** un día sin ventas, **When** se consulta el resumen, **Then** devuelve total 0, 0 ventas y los tres métodos
   de pago en 0.
4. **Given** una venta registrada a las 19:30 del 9 de diciembre en Colombia (00:30 del 10 de diciembre en hora
   universal), **When** se consulta el resumen del 9 de diciembre en Colombia, **Then** esa venta cuenta en ese día.
5. **Given** una venta registrada a las 23:59 del 8 de diciembre en Colombia, **When** se consulta el resumen del 9 de
   diciembre, **Then** esa venta no cuenta.
6. **Given** una venta registrada a las 00:00 del 9 de diciembre en Colombia, **When** se consulta el resumen del 9 de
   diciembre, **Then** sí cuenta (el día empieza a las 00:00 y termina antes de las 00:00 del día siguiente).

---

### User Story 4 - Ver lo más vendido (Priority: P2)

El administrador consulta los productos más vendidos en un periodo (por defecto hoy y los 5 primeros), con unidades y
dinero vendido.

**Why this priority**: Lo usa Jarvis (006) en una de sus preguntas de ejemplo, pero la venta y el resumen funcionan sin
él.

**Independent Test**: Tras cargar los datos de prueba, se pide el primero y se obtiene Gaseosa 400 ml con 11 unidades.

**Acceptance Scenarios**:

1. **Given** la base de prueba recién cargada, **When** se piden los más vendidos de hoy con límite 1, **Then**
   devuelve solo «Gaseosa 400 ml» con 11 unidades y 27500 pesos.
2. **Given** la base de prueba recién cargada, **When** se piden los más vendidos sin parámetros, **Then** devuelve
   como máximo 5 productos de hoy, ordenados de más a menos unidades.
3. **Given** la venta de demostración registrada, **When** se pide el primero, **Then** devuelve «Gaseosa 400 ml» con
   13 unidades y 32500 pesos.
4. **Given** un periodo sin ventas, **When** se piden los más vendidos, **Then** devuelve una lista vacía con 200.

---

### User Story 5 - Listar las ventas de un periodo (Priority: P3)

El administrador consulta las ventas registradas entre dos fechas (por defecto hoy), con su hora en Colombia, total y
método de pago.

**Why this priority**: Útil para revisar, pero ninguna prueba de la entrega depende de él.

**Independent Test**: Tras cargar los datos de prueba, la lista de hoy tiene 9 ventas que suman 86400.

**Acceptance Scenarios**:

1. **Given** la base de prueba recién cargada, **When** se listan las ventas de hoy, **Then** aparecen 9 ventas cuya
   suma de totales es 86400, con hora de Colombia.
2. **Given** un periodo sin ventas, **When** se listan las ventas, **Then** devuelve una lista vacía con 200.

---

### User Story 6 - Cargar las 9 ventas de prueba (Priority: P1)

Un integrante ejecuta la carga de datos de prueba con reinicio el mismo día de la presentación y obtiene las 9 ventas
de referencia con la fecha de hoy en Colombia, sin volver a descontar stock ni enviar correos.

**Why this priority**: Sin estas ventas no se pueden verificar P07, P08 ni las preguntas de Jarvis.

**Independent Test**: Se ejecuta la carga a cualquier hora y el resumen del día da $86.400 y 9 ventas.

**Acceptance Scenarios**:

1. **Given** cualquier estado de la base, **When** se ejecuta la carga con reinicio, **Then** quedan las 9 ventas de la
   tabla de referencia con sus líneas, totales y métodos de pago, y los stocks del catálogo no se descuentan de nuevo.
2. **Given** la carga ejecutada a las 00:05 de Colombia, **When** se consulta el resumen del día, **Then** sigue dando
   86400 y 9 ventas: la carga reparte las 9 ventas a partes iguales entre las 00:00 de hoy en Colombia y el momento de
   la carga (la venta i en inicio + (ahora − inicio) × i / 10), así que ninguna queda en el día anterior ni en el
   futuro.
3. **Given** la carga ejecutada, **When** se revisa el correo de la tienda, **Then** no llegó ningún aviso por esas
   ventas.

### Edge Cases

- Dos ventas simultáneas del último producto disponible: solo una se registra; la otra recibe 409 y el stock nunca
  queda negativo.
- La venta deja un producto exactamente en su mínimo: aparece en la lista de stock bajo de la respuesta.
- La venta no deja ningún producto en stock bajo: la lista de stock bajo de la respuesta viene vacía.
- Un producto se desactiva mientras está en un carrito: la venta responde 404 y nada cambia.
- Un producto cambia de precio después de una venta: las ventas anteriores conservan su precio unitario y su total.
- El servidor trabaja en hora universal: el resumen, los más vendidos y la lista de ventas siguen usando el día de
  Colombia.
- El correo o Jarvis no están disponibles: la venta se registra igual (los avisos son de la spec 005).
- Límite de más vendidos en 0, negativo, mayor que 50 o no numérico: 422.
- Empate en unidades: primero el que más dinero vendió y, si sigue el empate, por nombre en orden alfabético. Un
  producto desactivado sigue apareciendo en lo más vendido del periodo en que se vendió.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Toda operación de ventas, resumen y reportes MUST exigir la clave compartida (401 si falta o es
  incorrecta).
- **FR-002**: El sistema MUST registrar una venta a partir solo de productos, cantidades y método de pago; el precio
  unitario, los subtotales y el total MUST calcularse con los precios del catálogo en el momento de la venta.
- **FR-003**: El sistema MUST sumar las cantidades repetidas de un mismo producto antes de validar el stock.
- **FR-004**: Registrar una venta MUST ser una sola operación de todo o nada: o se descuenta el stock de todos los
  productos y se guardan la venta y sus líneas, o no cambia nada.
- **FR-005**: Si algún producto no tiene stock suficiente, el sistema MUST responder 409 con el mensaje
  «Stock insuficiente: {producto} (disponible {stock})» y no cambiar nada.
- **FR-006**: Si algún producto no existe o está desactivado, el sistema MUST responder 404 con el mensaje «Producto
  no encontrado (id {id})» del primero que falle y no cambiar nada; este rechazo se informa antes que una falta de
  stock.
- **FR-007**: El sistema MUST rechazar con 422 un carrito vacío, cantidades menores o iguales a 0 y métodos de pago
  distintos de efectivo, tarjeta y transferencia.
- **FR-008**: El stock MUST NOT quedar negativo nunca, incluso con ventas simultáneas.
- **FR-009**: La respuesta de una venta registrada MUST incluir número de venta, total, fecha y hora en Colombia y los
  productos de la venta que quedaron con stock menor o igual a su mínimo, ordenados por su
  identificador.
- **FR-010**: El resumen del día MUST devolver fecha, total, número de ventas, número de productos en stock bajo y el
  total por cada uno de los tres métodos de pago (aunque sea 0).
- **FR-011**: «Hoy» y todo filtro por fechas MUST calcularse con el día calendario de America/Bogota (desde las 00:00
  hasta antes de las 00:00 del día siguiente), aunque el servidor use otra zona.
- **FR-012**: El reporte de más vendidos MUST devolver nombre, unidades y dinero vendido, ordenado por unidades de
  mayor a menor, por defecto del día de hoy y con 5 productos como máximo.
- **FR-013**: El sistema MUST listar las ventas de un periodo, por defecto hoy, en orden cronológico, cada una con
  número, fecha y hora de Colombia, total, método de pago y sus líneas (producto, cantidad, precio unitario y
  subtotal).
- **FR-014**: La carga de datos de prueba con reinicio MUST dejar las 9 ventas de referencia con fecha de hoy en
  Colombia y horas anteriores a la carga, sin descontar stock ni enviar avisos.
- **FR-015**: Los mensajes de error MUST estar en español y los valores de dinero en pesos enteros.
- **FR-016**: Los contratos exactos (rutas, cuerpos, respuestas y códigos) MUST ser los de `references/api.md` y
  `references/modelo-datos.md` de la skill `pos-jarvis`; el plan los copia.

### Key Entities

- **Venta**: una compra completa. Atributos: número, fecha y hora de registro, total en pesos (mayor que 0) y método de
  pago (efectivo, tarjeta o transferencia). Tiene una o más líneas.
- **Línea de venta**: un producto dentro de una venta. Atributos: producto, cantidad (mayor que 0), precio unitario del
  momento y subtotal. Pertenece a una venta y a un producto.
- **Producto** (de la spec 002): su stock baja con cada venta registrada.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: P04 a P08 pasan en el entorno publicado: vender 2 gaseosas deja stock 22; vender 10 galletas con stock 5
  responde 409 y el stock sigue en 5; la venta mixta con un producto insuficiente no guarda nada; el resumen tras la
  carga da $86.400 y 9 ventas (efectivo 48.100, tarjeta 16.100, transferencia 22.200); la venta de demostración deja
  el día en $98.100 y 10 ventas.
- **SC-002**: Tras la carga de datos de prueba, el más vendido del día es Gaseosa 400 ml con 11 unidades.
- **SC-003**: El resumen del día coincide con el día calendario de Colombia en las pruebas automáticas de los bordes
  (00:00, 23:59 y una venta después de las 19:00 de Colombia, que en hora universal ya es el día siguiente).
- **SC-004**: En el 100 % de las ventas rechazadas, el stock y el número de ventas quedan idénticos a los de antes del
  intento.
- **SC-005**: La carga de datos de prueba da $86.400 y 9 ventas en el resumen sin importar la hora del día en que se
  ejecute.

## Assumptions

- El catálogo, la clave y los productos de prueba vienen de la spec 002.
- Los correos de venta y de stock bajo son de la spec 005; esta spec solo devuelve en la respuesta los productos en
  stock bajo para que esa spec los use.
- Las pantallas de venta, carrito y resumen son de la spec 004.
- No hay devoluciones, anulaciones ni edición de ventas (fuera de alcance).
- Los filtros de fechas de la lista de ventas y de más vendidos son fechas de calendario de Colombia en formato
  AAAA-MM-DD, ambas incluidas; cada una que falte se toma como hoy. Una fecha mal escrita o una fecha inicial
  posterior a la final se rechazan con 422. El límite de más vendidos va de 1 a 50.
- La venta de demostración se paga en efectivo (como en el ejemplo de `references/api.md`); con otro método cambia el
  reparto por método de pago, no el total.
- Las pruebas automáticas usan una base de datos separada de la de producción.
