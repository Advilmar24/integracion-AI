# Feature Specification: Notificaciones por correo

**Feature Branch**: `005-notificaciones-correo`

**Created**: 2026-12-07

**Status**: Aprobada por la persona para avanzar (2026-12-08). Decisiones 005-a a 005-i en `plan.md`. Falta la revisión formal del otro integrante (T001).

**Input**: User description: "Enviar un correo al registrar una venta, cuando un producto quede en stock bajo y cuando
el administrador pida el resumen del día."

**Responsables**: B · **Depende de**: 003 y 004

**Implementación**: ✅ Código y pruebas locales (2026-12-08) · ⬜ Despliegue

## Clarifications

### Session 2026-12-08

- Q: ¿El correo de resumen lista los productos bajos o solo dice cuántos son? → A: los lista con nombre, stock y
  mínimo (decisión **005-a**, aplicada el 2026-12-08 con la recomendación, por instrucción de la persona; pendiente
  de revisión del otro integrante). Las decisiones técnicas 005-b a 005-i están en [plan.md](./plan.md#decisiones).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Correo de cada venta (Priority: P1)

Cada vez que se confirma una venta, el administrador recibe un correo en español con el número de venta, los productos
vendidos, el total y el método de pago.

**Why this priority**: Es la evidencia más directa del requisito E3 (función serverless de Cloudflare que envía
correos) y ocurre en la venta de demostración.

**Independent Test**: Se hace la venta de demostración y se revisa la bandeja de entrada (y spam) del correo
configurado.

**Acceptance Scenarios**:

1. **Given** el sistema con la función de notificaciones configurada, **When** se confirma la venta de demostración
   (2 × Gaseosa 400 ml + 1 × Papas 45 g + 3 × Chocolatina en efectivo), **Then** llega un correo con el número de
   venta, cada producto con su cantidad y subtotal, el total $11.700 y el pago «Efectivo».
2. **Given** una venta rechazada por falta de stock, **When** el sistema responde el rechazo, **Then** no se envía
   ningún correo.
3. **Given** una venta confirmada, **When** el administrador mira la pantalla, **Then** la confirmación aparece sin
   esperar a que salga el correo.

---

### User Story 2 - La venta nunca depende del correo (Priority: P1)

Si la función de notificaciones o el servicio de correo no están disponibles, la venta se guarda igual y el
administrador sigue vendiendo; el problema solo queda anotado en el registro del sistema.

**Why this priority**: Es una regla de oro del proyecto (RNF04) y la prueba P10 de la entrega.

**Independent Test**: Se configura una dirección de notificaciones que no responde, se vende y se verifica que la
venta, el stock y el resumen cambian como siempre.

**Acceptance Scenarios**:

1. **Given** la función de notificaciones caída o inalcanzable, **When** se registra una venta, **Then** la venta se
   confirma con el mismo total, el stock se descuenta y el resumen del día la incluye (P10).
2. **Given** la función de notificaciones caída, **When** se registra una venta, **Then** la respuesta al
   administrador no tarda más de lo normal por culpa del correo y el fallo queda en el registro.
3. **Given** la dirección de notificaciones sin configurar (trabajo local o pruebas), **When** se registra una venta,
   **Then** el evento solo se anota en el registro y la venta funciona igual.

---

### User Story 3 - Aviso de stock bajo (Priority: P2)

Cuando una venta deja uno o más de sus productos en su stock mínimo o por debajo, el administrador recibe un correo que
lista esos productos con su stock actual y su mínimo.

**Why this priority**: Cubre el segundo correo de RF08 y sale gratis en la venta de demostración (Papas 45 g queda en
5 con mínimo 8).

**Independent Test**: Se hace la venta de demostración y se verifica que, además del correo de venta, llega uno de
stock bajo con Papas 45 g.

**Acceptance Scenarios**:

1. **Given** los datos de prueba recién cargados, **When** se confirma la venta de demostración, **Then** llega un
   correo de stock bajo que lista «Papas 45 g: stock 5, mínimo 8» y ningún otro producto.
2. **Given** una venta cuyos productos quedan todos por encima de su mínimo (por ejemplo 1 × Café 250 g), **When** se
   confirma, **Then** solo llega el correo de venta.
3. **Given** un producto que no estaba en la venta y ya estaba bajo (Galletas), **When** se confirma otra venta,
   **Then** el correo de stock bajo no lo incluye.

---

### User Story 4 - Resumen del día por correo (Priority: P2)

El administrador pulsa «Enviar resumen» en la pestaña Jarvis y recibe un correo con la fecha, el total vendido, el
número de ventas y el stock bajo del día.

**Why this priority**: Completa los tres correos de RF08 y permite mostrar E3 sin hacer otra venta.

**Independent Test**: Con los datos de prueba recién cargados se pulsa «Enviar resumen» y se revisa el correo.

**Acceptance Scenarios**:

1. **Given** los datos de prueba recién cargados, **When** se pulsa «Enviar resumen», **Then** la pantalla confirma
   que el resumen se pidió y llega un correo con la fecha de hoy en hora de Colombia, $86.400, 9 ventas y 2 productos
   bajos.
2. **Given** la venta de demostración registrada, **When** se pulsa «Enviar resumen», **Then** el correo dice $98.100
   y 10 ventas.
3. **Given** un día sin ventas, **When** se pulsa «Enviar resumen», **Then** llega un correo con $0 y 0 ventas.
4. **Given** la petición se está procesando, **When** se vuelve a pulsar el botón, **Then** no se envía un segundo
   pedido (el botón queda deshabilitado mientras tanto).
5. **Given** la clave de administrador no válida, **When** se pide el resumen, **Then** el sistema lo rechaza y la
   aplicación vuelve al acceso.

---

### User Story 5 - Solo el sistema puede pedir correos (Priority: P1)

La función de notificaciones rechaza cualquier pedido que no traiga el secreto compartido, para que nadie pueda usarla
para enviar correos.

**Why this priority**: La dirección de la función es pública; sin esta protección cualquiera podría gastar el cupo del
servicio de correo.

**Independent Test**: Se envía un evento válido con un secreto incorrecto y se recibe el rechazo, sin que llegue
correo.

**Acceptance Scenarios**:

1. **Given** la función publicada, **When** recibe un envío con el secreto incorrecto o sin secreto, **Then** responde
   «No autorizado» y no envía correo.
2. **Given** la función publicada, **When** recibe algo que no es un envío, **Then** responde «Método no permitido».
3. **Given** la función publicada, **When** recibe un envío con el secreto correcto pero un evento desconocido o mal
   formado, **Then** responde «Evento inválido» y no envía correo.
4. **Given** la función publicada, **When** el servicio de correo rechaza el envío, **Then** responde que el envío
   falló, y el sistema solo lo anota en el registro.

### Edge Cases

- Remitente de prueba del servicio de correo: solo entrega al correo con el que se creó la cuenta del servicio. Si el
  destinatario configurado es otro, el servicio rechaza el envío, la función responde que falló y la venta no se
  afecta. El destinatario configurado MUST ser el correo de esa cuenta.
- El correo llega a spam: se revisa la carpeta de spam antes de declarar la prueba fallida.
- La función tarda más de 5 segundos: el sistema deja de esperar, lo anota en el registro y no reintenta.
- Varias ventas seguidas: cada una produce su propio correo de venta; el orden de llegada puede variar.
- La venta de demostración deja Papas 45 g en stock bajo aunque ya estaba bajo antes de la venta: el aviso se envía
  igual, porque la regla es «queda en su mínimo o por debajo» después de la venta.
- El resumen se pide justo después de medianoche en Colombia: refleja el día nuevo (en hora de Colombia), aunque el
  servidor esté en UTC.
- «Enviar resumen» con la función caída: la pantalla confirma que el resumen se pidió (el sistema lo acepta para envío),
  pero el correo no llega; el fallo queda en el registro. La pantalla no promete que el correo ya llegó.
- Nombres de productos con tildes o «ñ»: se ven correctamente en el correo.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST avisar a la función de notificaciones con un evento de venta cada vez que se confirma una
  venta, y nunca cuando se rechaza.
- **FR-002**: El sistema MUST avisar con un evento de stock bajo cuando una venta deja uno o más de sus productos en su
  mínimo o por debajo, listando solo esos productos con nombre, stock y mínimo.
- **FR-003**: El aviso MUST salir después de confirmar la venta, sin retrasar la respuesta al administrador y con una
  espera máxima de 5 segundos.
- **FR-004**: Un fallo, demora o ausencia de la función de notificaciones MUST NOT revertir ni impedir la venta; solo
  se anota en el registro.
- **FR-005**: Si la dirección de la función no está configurada, el sistema MUST solo anotar el evento en el registro.
- **FR-006**: El sistema MUST ofrecer una acción protegida con la clave de administrador para pedir el resumen del día
  por correo, que responda de inmediato que el pedido fue aceptado.
- **FR-007**: La pestaña Jarvis MUST tener el botón «Enviar resumen», deshabilitado mientras se procesa, que muestre la
  confirmación o el error en español.
- **FR-008**: El resumen del día MUST calcular «hoy» en hora de Colombia e incluir fecha, total vendido, número de
  ventas y la lista de productos en stock bajo, cada uno con nombre, stock y mínimo (005-a).
- **FR-009**: La función de notificaciones MUST aceptar solo envíos con el secreto compartido y responder según el
  contrato de `references/notificaciones.md`: aceptado, evento inválido, no autorizado, método no permitido o envío
  fallido.
- **FR-010**: Los tres correos MUST estar en español, con asunto claro y valores en pesos colombianos con punto de
  miles (por ejemplo $86.400) y el método de pago con su nombre en español.
- **FR-011**: El secreto compartido, la clave del servicio de correo y el destinatario MUST vivir solo en la
  configuración de cada servicio, nunca en el repositorio ni en el navegador; cada componente MUST tener su archivo de
  ejemplo de variables sin valores reales.
- **FR-012**: La función de notificaciones MUST publicarse solo por línea de comandos y quedar registrada en
  `docs/despliegue.md`.

### Key Entities

- **Evento de notificación**: un tipo (venta, stock bajo o resumen del día) y sus datos; contrato en
  `references/notificaciones.md`.
  - Venta: número de venta, productos (nombre, cantidad, subtotal), total y método de pago.
  - Stock bajo: productos con nombre, stock y mínimo.
  - Resumen del día: fecha, total, número de ventas y productos en stock bajo (nombre, stock y mínimo).
- **Correo**: asunto y texto en español armados por la función a partir del evento; un único destinatario configurado.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Tras la venta de demostración llegan dos correos (venta por $11.700 y stock bajo con Papas 45 g) y, tras
  pulsar «Enviar resumen», un tercero con $98.100 y 10 ventas; los tres en menos de 2 minutos (P09).
- **SC-002**: Con la función de notificaciones inalcanzable, una venta se confirma y el resumen del día aumenta en su
  total y en una venta (P10).
- **SC-003**: Un envío directo a la función con un secreto incorrecto recibe «No autorizado» y no genera correo.
- **SC-004**: El tiempo de confirmación de una venta es el mismo con la función disponible o caída (sin espera visible
  por el correo).
- **SC-005**: Una búsqueda del secreto compartido y de la clave del servicio de correo en el repositorio y en el sitio
  publicado no encuentra ninguna.

## Assumptions

- Se usa el remitente de prueba del servicio de correo; no hay dominio propio (fuera de alcance), así que solo se
  entrega al correo de la cuenta del servicio, que es el destinatario configurado.
- Un solo destinatario para los tres correos; no hay preferencias de notificación ni listas de correos.
- No hay reintentos ni cola de correos: si un envío falla, se pierde y queda en el registro.
- El esqueleto de la función (rechazos «Método no permitido» y «No autorizado») ya existe desde la spec 001; esta spec
  agrega el armado y el envío de los tres correos.
- La carga de datos de prueba no envía correos.
- Editar el stock desde Inventario no envía aviso de stock bajo; solo las ventas lo hacen.
