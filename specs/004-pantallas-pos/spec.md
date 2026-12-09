# Feature Specification: Pantallas del POS

**Feature Branch**: `004-pantallas-pos`

**Created**: 2026-12-07

**Status**: Aprobada. Decisiones 004-a a 004-e aprobadas por la persona el 2026-12-08 (ver plan.md); código fusionado en `main` (PR #1). Falta la aprobación formal del otro integrante (T001).

**Input**: User description: "Crear las pantallas de acceso, inventario y venta, con carrito y resumen del día, claras
para proyectar y en español."

**Responsables**: B · **Depende de**: 002 y 003

**Implementación**: ✅ Código y pruebas locales (2026-12-08) · ⬜ Despliegue

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entrar con la clave (Priority: P1)

El administrador abre la aplicación web, escribe la clave de administrador y entra al POS. Si la clave no es válida,
ve un mensaje y se queda en la pantalla de acceso.

**Why this priority**: Todas las demás pantallas necesitan la clave para hablar con el sistema; sin acceso no se puede
demostrar nada.

**Independent Test**: Se escribe una clave incorrecta (no entra) y luego la correcta (entra a la aplicación).

**Acceptance Scenarios**:

1. **Given** la pantalla de acceso, **When** el administrador escribe la clave correcta y confirma, **Then** el
   sistema la valida y la aplicación muestra la barra superior «Mi Tienda POS» · Inventario · Vender · Jarvis.
2. **Given** la pantalla de acceso, **When** escribe una clave incorrecta, **Then** ve «Clave incorrecta» (o un
   mensaje equivalente en español) y sigue en la pantalla de acceso.
3. **Given** el campo de clave vacío, **When** intenta entrar, **Then** no se consulta al sistema y se le pide escribir
   la clave.
4. **Given** una sesión abierta, **When** el sistema responde que la clave no es válida en cualquier pantalla,
   **Then** la aplicación olvida la clave y vuelve a la pantalla de acceso.
5. **Given** una sesión abierta, **When** se recarga la página en la misma pestaña, **Then** sigue dentro sin volver a
   escribir la clave; al cerrar la pestaña la clave se olvida.

---

### User Story 2 - Vender desde el carrito (Priority: P1)

El administrador busca productos, los agrega al carrito, ajusta cantidades, elige el método de pago y cobra. El
sistema registra la venta y la pantalla muestra el número de venta y el total que calculó el sistema.

**Why this priority**: Es el flujo principal de la tienda y el centro de la demostración (P08).

**Independent Test**: Con los datos de prueba recién cargados se hace la venta de demostración y se comprueba el total,
el stock y el resumen del día.

**Acceptance Scenarios**:

1. **Given** la pantalla Vender, **When** se abre, **Then** muestra un buscador y una tarjeta por cada producto activo
   con nombre, precio, stock y botón «+».
2. **Given** productos en pantalla, **When** se escribe parte de un nombre en el buscador, **Then** solo quedan los
   productos que lo contienen, sin distinguir mayúsculas ni tildes (con la misma tolerancia que la búsqueda de la
   spec 002).
3. **Given** el carrito, **When** se pulsa «+» en un producto o se cambia su cantidad, **Then** el carrito muestra cada
   producto con su cantidad y subtotal, y un TOTAL de referencia; una cantidad llevada a cero quita el producto.
4. **Given** un carrito con productos, **When** se elige el método de pago (Efectivo, Tarjeta o Transferencia) y se
   pulsa «Cobrar», **Then** el sistema registra la venta y la pantalla muestra «Venta N registrada» con el total que
   devolvió el sistema, vacía el carrito y actualiza el stock de las tarjetas.
5. **Given** los datos de prueba recién cargados, **When** se vende 2 × Gaseosa 400 ml + 1 × Papas 45 g +
   3 × Chocolatina en efectivo, **Then** se muestra un total de $11.700, el stock queda en 22, 5 y 37, y la pantalla
   avisa que Papas 45 g quedó en stock bajo.
6. **Given** un carrito con más unidades de las disponibles (por ejemplo 10 × Galletas con stock 5), **When** se pulsa
   «Cobrar», **Then** se muestra el mensaje del sistema («Stock insuficiente: Galletas (disponible 5)»), el carrito se
   conserva tal cual y el stock no cambia.
7. **Given** el carrito vacío, **When** se mira la pantalla, **Then** «Cobrar» está deshabilitado y se lee un mensaje
   como «Agrega productos para empezar una venta».

---

### User Story 3 - Ver el resumen del día (Priority: P1)

El administrador abre la pestaña Jarvis y ve tres tarjetas grandes: «Vendido hoy», «Ventas hoy» y «Productos bajos»,
con las cifras que entrega el sistema.

**Why this priority**: Cierra la venta de demostración (el día pasa de $86.400 a $98.100) y es la base de la pantalla
donde luego vivirán el botón de resumen (spec 005) y el chat (spec 006).

**Independent Test**: Se abre la pestaña antes y después de la venta de demostración y se comparan las cifras.

**Acceptance Scenarios**:

1. **Given** los datos de prueba recién cargados, **When** se abre la pestaña Jarvis, **Then** se ve «Vendido hoy»
   $86.400, «Ventas hoy» 9 y «Productos bajos» 2.
2. **Given** la venta de demostración registrada, **When** se vuelve a la pestaña Jarvis, **Then** se ve $98.100, 10 y
   2, sin recargar la página manualmente.
3. **Given** un día sin ventas, **When** se abre la pestaña, **Then** se ve $0 y 0 ventas, no un error.

---

### User Story 4 - Administrar el inventario (Priority: P2)

El administrador busca productos, crea uno nuevo, edita uno existente y desactiva uno que ya no se vende. Una tabla le
muestra cuáles están bajos.

**Why this priority**: Es necesario para operar la tienda y para mostrar RF02 y RF03, pero la demostración puede
empezar con los productos de prueba ya cargados.

**Independent Test**: Se crea «Jugo 300 ml», se edita su precio, se desactiva y se verifica que deja de aparecer en
Inventario y en Vender.

**Acceptance Scenarios**:

1. **Given** los datos de prueba, **When** se abre Inventario, **Then** se ve una tabla Producto · Categoría · Precio ·
   Stock · Estado, con Papas 45 g y Galletas en «Bajo» y los demás en «OK».
2. **Given** Inventario, **When** se escribe en el buscador, **Then** la tabla se filtra por nombre con las mismas reglas.
3. **Given** el formulario «+ Nuevo producto», **When** se guarda Jugo 300 ml · Bebidas · $2.000 · stock 20 · mínimo 5,
   **Then** aparece en la tabla con estado «OK» y un mensaje de confirmación.
4. **Given** el formulario, **When** se guarda un nombre que ya existe, un precio en cero o un stock negativo, **Then**
   se muestra el mensaje en español que devuelve el sistema y el formulario conserva lo escrito.
5. **Given** un producto, **When** se edita su stock por debajo del mínimo y se guarda, **Then** su estado pasa a
   «Bajo».
6. **Given** un producto, **When** se pulsa «Desactivar» y se confirma, **Then** desaparece de Inventario y de Vender.

---

### User Story 5 - Pantallas que se entienden en cualquier situación (Priority: P2)

En cada pantalla el administrador siempre sabe qué está pasando: si se está cargando, si no hay datos, si algo falló
(y puede reintentar), si la clave dejó de valer o si la acción salió bien. Todo se lee bien proyectado.

**Why this priority**: La presentación se hace en proyector y con servicios gratuitos que pueden tardar en despertar;
una pantalla en blanco arruina la demostración.

**Independent Test**: Se apaga el backend, se abre cada pantalla y se comprueba el mensaje y el botón «Reintentar»;
luego se enciende y se reintenta.

**Acceptance Scenarios**:

1. **Given** cualquier pantalla con datos, **When** el sistema tarda en responder, **Then** se ve un indicador de carga.
2. **Given** una búsqueda sin resultados o un inventario vacío, **When** se muestra la pantalla, **Then** aparece un
   mensaje que explica qué hacer (por ejemplo «No hay productos con ese nombre»).
3. **Given** el sistema no disponible, **When** falla una consulta, **Then** se ve un mensaje en español y un botón
   «Reintentar» que repite la consulta.
4. **Given** cualquier pantalla, **When** se recarga el navegador en esa ruta en la dirección pública, **Then** no
   aparece un error de página no encontrada (P14).
5. **Given** cualquier valor de dinero, **When** se muestra, **Then** usa pesos colombianos sin decimales y con punto
   de miles (por ejemplo $11.700).

### Edge Cases

- Doble clic en «Cobrar»: el botón se deshabilita mientras se procesa; no se registran dos ventas.
- Falla la conexión al cobrar (sin respuesta del sistema): se muestra el error y el carrito se conserva; no se reintenta
  solo. Antes de volver a cobrar se puede revisar el resumen del día, porque la venta pudo haberse guardado.
- El mismo producto se agrega varias veces: el carrito lo muestra en una sola línea con la cantidad sumada.
- El total del carrito no coincide con el del sistema (por ejemplo, alguien cambió un precio): vale y se muestra el del
  sistema.
- Un producto del carrito fue desactivado por otra persona: el sistema rechaza la venta, se muestra su mensaje y el
  carrito se conserva para quitar ese producto.
- Producto con stock 0: su tarjeta lo muestra como «Agotado». La pantalla no impide agregar más unidades que el stock
  mostrado: el sistema decide y, si no alcanza, se muestra su mensaje y el carrito se conserva (así se demuestra P05
  desde la interfaz).
- El servicio gratuito está dormido: la primera carga tarda; se ve el indicador y, si se agota el tiempo, el error con
  «Reintentar».
- Mensajes de error del sistema que no son un texto simple (por ejemplo validaciones de formulario): se muestra un
  mensaje genérico en español («Revisa los datos del formulario») en lugar de texto técnico.
- Precio o stock escritos con puntos o letras en el formulario: no se envían hasta ser números enteros válidos.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: La aplicación MUST pedir la clave de administrador, validarla consultando al sistema y entrar solo si es
  válida; con clave inválida MUST mostrar un mensaje y quedarse en el acceso.
- **FR-002**: La aplicación MUST enviar la clave en cada consulta, conservarla solo mientras la pestaña esté abierta y,
  ante cualquier respuesta de clave inválida, olvidarla y volver al acceso.
- **FR-003**: La aplicación MUST mostrar una barra superior con «Mi Tienda POS», Inventario, Vender y Jarvis.
- **FR-004**: Inventario MUST listar los productos activos en una tabla Producto · Categoría · Precio · Stock · Estado,
  donde Estado es «Bajo» si el stock es menor o igual al mínimo y «OK» en otro caso.
- **FR-005**: Inventario MUST permitir buscar por nombre, crear, editar y desactivar productos (con confirmación antes
  de desactivar), mostrando los mensajes del sistema cuando rechaza un dato.
- **FR-006**: Vender MUST mostrar los productos activos con nombre, precio y stock, permitir buscarlos y agregarlos a un
  carrito con cantidades editables y subtotales.
- **FR-007**: Vender MUST permitir elegir el método de pago entre Efectivo, Tarjeta y Transferencia, y cobrar enviando
  solo productos, cantidades y método de pago (nunca precios ni totales).
- **FR-008**: El total del carrito MUST presentarse como referencia; tras cobrar, la pantalla MUST mostrar el número de
  venta y el total devuelto por el sistema, vaciar el carrito y refrescar el stock.
- **FR-009**: Si el sistema rechaza la venta por falta de stock, la pantalla MUST mostrar su mensaje y conservar el
  carrito sin cambios.
- **FR-010**: Tras una venta que deje productos en stock bajo, la pantalla MUST avisar cuáles quedaron bajos.
- **FR-011**: La pestaña Jarvis MUST mostrar «Vendido hoy», «Ventas hoy» y «Productos bajos» con las cifras del
  sistema, actualizadas cada vez que se abre.
- **FR-012**: Cada pantalla MUST cubrir los estados cargando, vacío, error con «Reintentar», clave inválida (volver al
  acceso) y éxito.
- **FR-013**: Todos los textos MUST estar en español y los valores de dinero en pesos colombianos sin decimales.
- **FR-014**: Las pantallas MUST ser legibles en un proyector: letra grande y buen contraste.
- **FR-015**: Recargar cualquier ruta en la dirección pública MUST abrir la pantalla correcta, sin error de página no
  encontrada.
- **FR-016**: La aplicación MUST conectarse al sistema solo a través de las direcciones configuradas y de los
  contratos de `references/api.md`; MAY usar respuestas simuladas con esas mismas formas si el sistema aún no
  estuviera disponible.
- **FR-017**: El código que llega al navegador MUST contener solo direcciones de los servicios, nunca claves.

### Key Entities

- **Sesión**: la clave de administrador escrita en el acceso; vive solo en la pestaña abierta.
- **Carrito**: lista temporal de productos y cantidades con un método de pago; no se guarda hasta cobrar y desaparece
  al cobrar con éxito.
- **Producto, Venta y Resumen del día**: los definen las specs 002 y 003; esta spec solo los muestra y los usa (ver
  `references/api.md`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Con los datos de prueba recién cargados, la venta de demostración se completa de principio a fin en
  menos de 1 minuto y deja $11.700 en la venta y $98.100 con 10 ventas en el resumen (P08).
- **SC-002**: Un intento de vender 10 Galletas con stock 5 muestra el mensaje de stock insuficiente, conserva el
  carrito y el stock sigue en 5.
- **SC-003**: Recargar Inventario, Vender y Jarvis en la dirección pública no da error en ninguno de los tres casos
  (P14).
- **SC-004**: Con el backend apagado, las tres pantallas muestran un mensaje en español con «Reintentar» y ninguna queda
  en blanco.
- **SC-005**: Proyectadas, las cifras del resumen y el total del carrito se leen desde el fondo de un salón de clase.
- **SC-006**: Una búsqueda de la clave en el código publicado del sitio no la encuentra.

## Assumptions

- Las specs 002 y 003 entregan los endpoints de `references/api.md` (ya implementados en local al planear la 004), así
  que la 004 se conecta directamente al sistema.
- El acceso se valida con la consulta del resumen del día porque es una lectura sin efectos.
- El resumen del día vive en la pestaña Jarvis: en esta spec solo muestra las tres tarjetas; el botón «Enviar resumen»
  lo agrega la spec 005 y el chat la spec 006.
- El método de pago empieza en Efectivo.
- No hay cierre de sesión explícito: basta cerrar la pestaña. No hay usuarios ni roles (alcance cerrado).
- Solo pantallas de escritorio para la demostración; no se exige diseño para celular.
- La clave no forma parte del código publicado: la escribe el administrador en el acceso y la aplicación la guarda solo
  en el almacenamiento de esa pestaña, que el navegador borra al cerrarla. Esto es compatible con la regla de no tener
  secretos en el navegador, que se refiere al código y a la configuración publicados.
- La página de estado de los servicios de la spec 001 se conserva en una dirección aparte, sin clave y fuera de la
  barra superior; la dirección principal abre Vender.
