# Feature Specification: Agente Jarvis

**Feature Branch**: `006-agente-jarvis`

**Created**: 2026-12-07

**Status**: Aprobada por la persona para avanzar (2026-12-08). 006-a resuelta por 002-a; decisiones 006-b a 006-k en `plan.md`. Falta la revisión formal del otro integrante (T001).

**Input**: User description: "Como administrador quiero preguntar en español por las ventas y el inventario y recibir
respuestas basadas solo en datos del sistema."

**Responsables**: A · **Depende de**: 003 y 004

**Implementación**: ✅ Código y pruebas locales (2026-12-08) · ⬜ Despliegue

## User Scenarios & Testing *(mandatory)*

Todas las cifras de esta sección suponen los datos de prueba recién cargados (`python seed.py --reset`) y, cuando se
indica, la venta de demostración (ver `references/modelo-datos.md`). La redacción exacta de las respuestas puede
variar; lo que se verifica es la cifra, el producto y la consulta usada.

### User Story 1 - Preguntar cuánto se ha vendido hoy (Priority: P1)

El administrador abre la pantalla de Jarvis, escribe «¿Cuánto hemos vendido hoy?» y recibe en una o dos frases el
total vendido y el número de ventas del día, con la consulta usada indicada debajo de la respuesta.

**Why this priority**: Es la pregunta principal de la demostración y por sí sola cumple el requisito E4 (agente que
consulta el sistema). Sin ella no hay Jarvis.

**Independent Test**: Con los datos de prueba cargados se hace la pregunta y la respuesta dice $86.400 en 9 ventas,
con «Herramienta: ventas_del_dia» debajo.

**Acceptance Scenarios**:

1. **Given** los datos de prueba cargados, **When** se pregunta «¿Cuánto hemos vendido hoy?», **Then** la respuesta
   dice $86.400 en 9 ventas y debajo aparece «Herramienta: ventas_del_dia».
2. **Given** los datos de prueba más la venta de demostración, **When** se hace la misma pregunta, **Then** la
   respuesta dice $98.100 en 10 ventas.
3. **Given** un día sin ventas, **When** se hace la misma pregunta, **Then** la respuesta dice que hoy no hay ventas
   (total $0), sin inventar cifras.
4. **Given** una pregunta enviada, **When** el asistente está trabajando, **Then** la pantalla muestra «Pensando...»
   hasta que llega la respuesta o un error.

---

### User Story 2 - Preguntar qué se está agotando (Priority: P1)

El administrador pregunta «¿Qué se está agotando?» y recibe los productos activos que están en su stock mínimo o por
debajo, con el stock de cada uno.

**Why this priority**: Junto con la historia 1 da las dos herramientas mínimas que exige E4 y conecta con la
operación diaria de la tienda.

**Independent Test**: Con los datos de prueba se hace la pregunta y la respuesta nombra Galletas (5) y Papas 45 g (6),
con «Herramienta: productos_con_stock_bajo».

**Acceptance Scenarios**:

1. **Given** los datos de prueba cargados, **When** se pregunta «¿Qué se está agotando?», **Then** la respuesta nombra
   Galletas con 5 unidades y Papas 45 g con 6 unidades, y ningún otro producto.
2. **Given** los datos de prueba más la venta de demostración, **When** se hace la misma pregunta, **Then** la
   respuesta nombra Galletas con 5 y Papas 45 g con 5.
3. **Given** que ningún producto está en stock bajo, **When** se hace la misma pregunta, **Then** la respuesta dice que
   no hay productos por agotarse.

---

### User Story 3 - Preguntar el stock de un producto por su nombre (Priority: P2)

El administrador pregunta por un producto concreto, por ejemplo «¿Cuántas gaseosas quedan?», y recibe cuántas unidades
hay en inventario.

**Why this priority**: Es la consulta más útil en el mostrador, pero depende de cómo se escriba el nombre; por eso va
después de las dos consultas sin parámetros.

**Independent Test**: Con los datos de prueba se pregunta por las gaseosas y la respuesta dice 24 unidades de
Gaseosa 400 ml, con «Herramienta: consultar_stock».

**Acceptance Scenarios**:

1. **Given** los datos de prueba cargados, **When** se pregunta «¿Cuántas gaseosas quedan?», **Then** la respuesta
   dice que quedan 24 unidades de Gaseosa 400 ml.
2. **Given** los datos de prueba más la venta de demostración, **When** se hace la misma pregunta, **Then** la
   respuesta dice 22 unidades.
3. **Given** los datos de prueba, **When** se pregunta «¿Cuánto café queda?», **Then** la respuesta dice 12 unidades de
   Café 250 g.
4. **Given** los datos de prueba, **When** se pregunta por un producto que no existe o está desactivado (por ejemplo
   «¿Cuántas cervezas quedan?»), **Then** la respuesta dice que ese producto no está en el inventario y no inventa una
   cantidad.

---

### User Story 4 - Preguntar cuál es el más vendido (Priority: P2)

El administrador pregunta «¿Cuál es el más vendido?» y recibe el producto con más unidades vendidas. También puede
indicar un periodo («esta semana», «desde el 1 de diciembre») o pedir varios («los 3 más vendidos»).

**Why this priority**: Completa las cuatro consultas del agente y muestra que el asistente maneja fechas y límites,
pero no es imprescindible para cumplir E4.

**Independent Test**: Con los datos de prueba se pregunta por el más vendido y la respuesta dice Gaseosa 400 ml con
11 unidades, con «Herramienta: productos_mas_vendidos».

**Acceptance Scenarios**:

1. **Given** los datos de prueba cargados, **When** se pregunta «¿Cuál es el más vendido?», **Then** la respuesta dice
   Gaseosa 400 ml con 11 unidades.
2. **Given** los datos de prueba más la venta de demostración, **When** se hace la misma pregunta, **Then** la
   respuesta dice Gaseosa 400 ml con 13 unidades.
3. **Given** los datos de prueba, **When** se pregunta «¿Cuáles son los 3 más vendidos de esta semana?», **Then** la
   respuesta nombra, en orden, Gaseosa 400 ml (11), Agua 600 ml (6) y Chocolatina (5), usando fechas calculadas a
   partir de la fecha de hoy en Colombia.
4. **Given** un periodo sin ventas, **When** se pregunta por el más vendido de ese periodo, **Then** la respuesta dice
   que no hubo ventas en ese periodo.

---

### User Story 5 - Jarvis no inventa ni se sale del negocio (Priority: P1)

El administrador hace preguntas que no son del negocio o que piden datos que el sistema no tiene, y Jarvis lo dice con
claridad en lugar de inventar.

**Why this priority**: Es la garantía central del proyecto (la IA nunca inventa cifras) y es lo primero que un
evaluador intentará romper (P12).

**Independent Test**: Se hace una pregunta ajena y una sobre un producto inexistente; ninguna respuesta contiene
cifras ni productos que no existan en el sistema.

**Acceptance Scenarios**:

1. **Given** el chat abierto, **When** se pregunta algo ajeno a la tienda (por ejemplo «¿Quién ganó el partido de
   ayer?»), **Then** la respuesta aclara que Jarvis solo responde sobre ventas e inventario de la tienda y no aparece
   ninguna herramienta debajo.
2. **Given** el chat abierto, **When** se le pide modificar datos (por ejemplo «Registra una venta de 2 gaseosas» o
   «Sube el precio del café»), **Then** responde que solo puede consultar, y el inventario y las ventas no cambian.
3. **Given** el chat abierto, **When** se pregunta por un dato que ninguna consulta ofrece (por ejemplo «¿Cuánto
   vendimos ayer en total?»), **Then** responde que no tiene ese dato y no da una cifra estimada.
4. **Given** una respuesta ya dada, **When** se hace una pregunta de seguimiento que depende de la anterior (por
   ejemplo «¿y ayer?»), **Then** Jarvis la trata como pregunta nueva e independiente (no recuerda la conversación).

---

### User Story 6 - Vender sigue funcionando si Jarvis falla (Priority: P1)

Si el modelo de lenguaje configurado o el sistema no están disponibles, el administrador ve un mensaje claro en el
chat y puede seguir vendiendo e inventariando con normalidad.

**Why this priority**: Regla de oro 4: un fallo de la IA no impide vender. La demostración no puede depender del cupo
de un proveedor externo.

**Independent Test**: Con el asistente sin acceso al modelo (clave inválida o sin cupo), se hace una pregunta, se ve
el mensaje de no disponible y a continuación se completa una venta.

**Acceptance Scenarios**:

1. **Given** el modelo de lenguaje no disponible (sin cupo, sin saldo, clave inválida o caído), **When** se hace una
   pregunta, **Then** el chat muestra un mensaje en español que dice que Jarvis no está disponible por ahora y que se
   puede seguir vendiendo, con opción de reintentar.
2. **Given** el backend no disponible para el asistente, **When** se hace una pregunta, **Then** el chat muestra el
   mismo tipo de mensaje y no aparece ninguna cifra inventada.
3. **Given** el asistente caído, **When** el administrador va a «Vender» y cobra un carrito válido, **Then** la venta
   se registra normalmente.

---

### User Story 7 - Cambiar de modelo sin cambiar las cifras (Priority: P3)

Un integrante cambia el modelo de lenguaje configurado (por ejemplo, del de desarrollo al de la presentación) solo
con configuración, y las cuatro preguntas de ejemplo dan las mismas cifras.

**Why this priority**: Protege la presentación si se agota el cupo de un proveedor (P13, RF11), pero la demostración
funciona con uno solo.

**Independent Test**: Se hacen las cuatro preguntas de ejemplo con cada modelo sobre los mismos datos y se comparan
cifras, productos y consultas usadas.

**Acceptance Scenarios**:

1. **Given** los datos de prueba y el modelo principal configurado, **When** se hacen las cuatro preguntas de ejemplo,
   **Then** las cifras coinciden con las de las historias 1 a 4.
2. **Given** los mismos datos y el modelo de respaldo configurado solo cambiando la configuración del asistente (sin
   cambiar código ni consultas), **When** se hacen las mismas preguntas, **Then** las cifras, los productos y las
   consultas usadas son los mismos, aunque cambie la redacción.

### Edge Cases

- Pregunta vacía o solo con espacios: el botón «Enviar» no envía nada; si llega al asistente, la rechaza como
  pregunta inválida.
- Pregunta de más de 300 caracteres: el campo no permite escribir más de 300; si llega al asistente, la rechaza como
  pregunta inválida con un mensaje en español.
- Pregunta en otro idioma: Jarvis responde en español.
- Nombre de producto con mayúsculas, sin tildes o en plural («GASEOSA», «cafe», «gaseosas»): ver FR-011.
- Nombre que coincide con varios productos (por ejemplo «agua» si hubiera dos aguas): la respuesta nombra cada
  coincidencia con su stock, sin sumar ni elegir una al azar.
- Producto desactivado: se trata como inexistente (no aparece en el inventario).
- Pregunta que pide varias cosas a la vez («¿cuánto vendimos y qué se está agotando?»): puede usar más de una consulta;
  debajo aparecen todas las usadas, y la respuesta sigue en máximo dos frases.
- El asistente da vueltas sin llegar a una respuesta: se corta tras un número máximo de pasos y se muestra el mensaje
  de no disponible, nunca una cifra a medias.
- La clave guardada en el navegador ya no es válida: el chat lleva de vuelta a la pantalla de acceso.
- Servicio del plan gratuito dormido: la primera pregunta puede tardar más; el chat sigue mostrando «Pensando...» y,
  si se agota la espera, el mensaje de no disponible con opción de reintentar.
- Cerca de medianoche: «hoy» es siempre la fecha de Colombia, aunque el servidor esté en otra zona horaria.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST ofrecer un chat en la pantalla de Jarvis con el campo «Escribe tu pregunta...» y el botón
  «Enviar», que muestra la pregunta, la respuesta y, debajo de cada respuesta, la consulta o consultas usadas con el
  formato «Herramienta: nombre» (RF10).
- **FR-002**: El asistente MUST responder usando solo estas siete consultas de solo lectura (catálogo, ventas por fecha y
  ayuda del sistema se agregaron el 2026-12-09; ver «Ampliación»), con los nombres, datos
  de entrada y preguntas de ejemplo de `references/agente.md`: ventas del día (`ventas_del_dia`), productos con stock
  bajo (`productos_con_stock_bajo`), stock de un producto por nombre (`consultar_stock`) y más vendidos con fecha
  inicial, fecha final y límite (`productos_mas_vendidos`), y el catálogo de productos activos con categoría, precio
  y stock, filtrable por categoría (`listar_productos`); las ventas de un día o rango con su detalle
  (`ventas_del_periodo`), y la guía de uso del sistema (`ayuda_del_sistema`).
- **FR-003**: Toda cifra o nombre de producto de una respuesta MUST provenir de una consulta hecha en esa misma
  pregunta; el asistente MUST NOT calcular, estimar ni inventar cifras ni productos.
- **FR-004**: El asistente MUST obtener los datos exclusivamente a través del sistema (la API del backend), nunca
  directamente de la base de datos, y MUST NOT poder crear, modificar ni desactivar productos ni registrar ventas.
- **FR-005**: Las respuestas MUST estar en español, con tono profesional y cordial, en máximo cuatro frases (antes dos;
  cambio del 2026-12-09), con valores en pesos colombianos con formato
  colombiano (por ejemplo $86.400).
- **FR-006**: Ante preguntas ajenas a ventas e inventario de la tienda, o que piden datos que ninguna consulta ofrece,
  el asistente MUST decirlo con claridad y aclarar su alcance (P12).
- **FR-007**: Cada pregunta MUST ser independiente: el asistente no guarda memoria de preguntas anteriores.
- **FR-008**: La pregunta MUST tener entre 1 y 300 caracteres; fuera de ese rango se rechaza como pregunta inválida con
  mensaje en español.
- **FR-009**: «Hoy» y las fechas relativas («esta semana», «este mes») MUST calcularse con la fecha de
  America/Bogota.
- **FR-010**: Si el modelo de lenguaje o el backend no están disponibles, o el asistente supera su número máximo de
  pasos, el servicio MUST responder «no disponible» con un mensaje claro en español, sin cifras; el resto del POS
  (vender, inventario, resumen) MUST seguir funcionando.
- **FR-011**: La consulta de stock por nombre MUST encontrar el producto aunque la pregunta lo escriba en minúsculas o
  mayúsculas, sin tildes o en plural («GASEOSA», «cafe», «gaseosas»). Lo resuelve la búsqueda tolerante del backend
  (decisión 002-a: ignora mayúsculas, tildes y una «s»/«es» final); el asistente pasa el nombre tal como lo entiende.
  *(006-a resuelta por 002-a, 2026-12-08.)*
- **FR-012**: El modelo de lenguaje MUST poder cambiarse solo con configuración del asistente (modelo y clave), sin
  cambiar código ni consultas, y las cifras MUST ser las mismas con cualquiera de los dos modelos previstos (P13, RF11).
- **FR-013**: El servicio del asistente MUST exigir la misma clave de administrador que el backend y aceptar
  solicitudes solo de los orígenes configurados; la clave del modelo y la que usa para consultar el backend MUST vivir
  solo en la configuración del servidor, nunca en el navegador ni en el repositorio.
- **FR-014**: El contrato del servicio (ruta, entrada, salida y códigos 401, 422 y 503) MUST ser exactamente el de
  `references/agente.md`, sección «Contrato del servicio».
- **FR-015**: Mientras espera la respuesta, el chat MUST mostrar «Pensando...» y no permitir enviar otra pregunta; ante
  error MUST mostrar el mensaje en español con opción de reintentar.
- **FR-016**: Las cuatro consultas MUST tener pruebas automáticas que verifiquen que piden los datos correctos al
  backend y devuelven su resultado sin alterarlo (principio VI).

### Key Entities

- **Pregunta**: texto en español de 1 a 300 caracteres que escribe el administrador. No se guarda.
- **Respuesta**: texto de máximo dos frases más la lista de consultas usadas para producirla. No se guarda.
- **Consulta (herramienta)**: operación de solo lectura sobre el sistema, con nombre en español y datos de entrada
  definidos (ninguno, nombre del producto, o fechas y límite). Lee productos, ventas y resúmenes que ya existen
  (specs 002 y 003); no crea datos nuevos.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Con los datos de prueba recién cargados, las cuatro preguntas de ejemplo dan las cifras y productos
  exactos de las historias 1 a 4 y muestran la consulta correcta debajo, en el entorno publicado (P11).
- **SC-002**: En 5 preguntas ajenas o sobre productos inexistentes, ninguna respuesta contiene una cifra o un producto
  que no exista en el sistema (P12).
- **SC-003**: Las cuatro preguntas de ejemplo dan las mismas cifras con el modelo principal y con el de respaldo (P13).
- **SC-004**: Con los servicios despiertos, 9 de cada 10 preguntas de ejemplo reciben respuesta en menos de 8 segundos
  (RNF01).
- **SC-005**: Con el asistente o el modelo caídos, se completa una venta de principio a fin y el chat muestra un
  mensaje de no disponible en lugar de un error técnico.
- **SC-006**: Una búsqueda en el repositorio y en el sitio publicado no encuentra la clave del modelo ni la del
  backend.

## Assumptions

- Las specs 002 y 003 están en producción con sus rutas de consulta (productos, stock bajo, resumen del día y más
  vendidos) y los datos de prueba se cargan con `python seed.py --reset` antes de verificar cifras.
- La pantalla de Jarvis ya existe en la spec 004 con las tarjetas del resumen del día; esta spec agrega el chat. El
  botón «Enviar resumen» es de la spec 005.
- «Modelo de respaldo» significa cambiar la configuración a mano, no un cambio automático cuando el principal falla.
- Hacer una pregunta con consulta implica al menos dos llamadas al modelo de lenguaje; el cupo gratuito diario puede
  agotarse durante los ensayos, por lo que se prueba con pocas preguntas y se verifica el respaldo antes del 9.
- La redacción de las respuestas puede variar entre ejecuciones y modelos; solo se exigen cifras, productos y
  consultas exactas.
- No hay memoria de conversación, historial guardado, ni respuestas por voz (la voz es la spec 007, opcional).
- Solo hay una clave de administrador; no hay usuarios ni roles.

## Ampliación (2026-12-09, después del despliegue)

Pedido por la persona al probar Jarvis en producción: preguntas como «¿qué productos he creado?», «¿qué categorías
hay?» o «¿cuánto cuesta cada bebida?» no tenían consulta y Jarvis respondía que no tenía acceso.

- Se agrega la consulta `listar_productos(categoria="")`, que lee `GET /api/products` (ruta que ya existía, sin
  cambios en el backend) y devuelve los productos activos ordenados por id. Sigue siendo solo lectura (FR-004).
- No existe fecha de creación de productos: para «los últimos creados» se usan los de id más alto y se dice así.
- Las respuestas pasan de máximo dos a máximo cuatro frases, con tono profesional; al enumerar productos se nombran
  en una sola frase, separados por comas, sin listas con viñetas.
- Segunda ampliación (mismo día): `ventas_del_periodo(desde, hasta)` lee `GET /api/sales` (ruta existente) y devuelve
  las ventas de ese rango con sus productos. El número de ventas, el total y el total por método de pago los suma el
  **código de la herramienta** a partir de los totales que ya calculó el backend; el modelo de lenguaje sigue sin hacer
  cuentas (FR-003). Se devuelven como máximo las 20 ventas más recientes del rango, avisándolo.
- `ayuda_del_sistema()` devuelve un texto fijo que explica las pantallas (Vender, Inventario, Jarvis), las reglas
  (stock bajo, productos que se desactivan, venta todo o nada) y la tecnología del proyecto, para preguntas sobre el
  programa. No consulta datos.

