# Feature Specification: Productos e inventario

**Feature Branch**: `002-productos-inventario`

**Created**: 2026-12-07

**Status**: Aprobada. Decisiones 002-a a 002-g aprobadas por la persona el 2026-12-08 (ver `plan.md`); código fusionado en `main` (PR #1). Falta la aprobación formal del otro integrante (T001).

**Input**: User description: "Como administrador quiero crear, editar, buscar y desactivar productos y ver cuáles
están en su stock mínimo o por debajo."

**Responsables**: A · **Depende de**: 001

**Implementación**: ✅ Código y pruebas locales (2026-12-08) · ⬜ Despliegue

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Solo quien tiene la clave usa la tienda (Priority: P1)

El administrador envía la clave compartida en cada solicitud. Sin ella, o con una clave equivocada, el sistema no
muestra ni modifica nada. La ruta de salud de la spec 001 sigue abierta.

**Why this priority**: Protege todos los datos de negocio y es la prueba P01 de la entrega. Todas las demás historias
dependen de esta regla.

**Independent Test**: Se consulta el catálogo sin clave y con una clave incorrecta, y en ambos casos se recibe un
rechazo por falta de autorización.

**Acceptance Scenarios**:

1. **Given** el backend publicado, **When** se consulta el catálogo sin clave, **Then** responde 401 con un mensaje en
   español y no devuelve productos (P01).
2. **Given** el backend publicado, **When** se consulta el catálogo con una clave incorrecta, **Then** responde 401.
3. **Given** el backend publicado, **When** se consulta la ruta de salud sin clave, **Then** responde que está en orden.
4. **Given** la clave correcta, **When** se consulta el catálogo, **Then** responde 200 con los productos activos.

---

### User Story 2 - Crear y editar productos (Priority: P1)

El administrador registra un producto con nombre, categoría, precio en pesos, stock y stock mínimo, y luego puede
corregir cualquiera de esos datos. El sistema rechaza datos inválidos y nombres repetidos.

**Why this priority**: Sin catálogo no hay ventas (spec 003). Cubre la prueba P02 y las reglas de validación de la
entrega.

**Independent Test**: Con la base de prueba cargada, se crea «Jugo 300 ml», se edita su precio y se intentan los casos
inválidos; cada uno responde con el código esperado.

**Acceptance Scenarios**:

1. **Given** la clave correcta, **When** se crea «Jugo 300 ml», categoría «Bebidas», precio 2000, stock 20, mínimo 5,
   **Then** responde 201 con el mismo producto, su identificador y estado activo.
2. **Given** el producto «Gaseosa 400 ml» ya existe, **When** se crea otro con el nombre «Gaseosa 400 ml», **Then**
   responde 409 con un mensaje en español y no se crea nada (P02).
3. **Given** la clave correcta, **When** se crea un producto con precio 0, **Then** responde 422 y no se crea nada.
4. **Given** la clave correcta, **When** se crea un producto con stock -1, **Then** responde 422 y no se crea nada.
5. **Given** la clave correcta, **When** se crea un producto sin indicar el mínimo, **Then** queda con mínimo 5.
6. **Given** «Jugo 300 ml» creado, **When** se edita enviando todos sus datos con el precio 2300, **Then** responde
   200 y el catálogo muestra el precio 2300.
7. **Given** dos productos existentes, **When** se edita uno y se le pone el nombre del otro, **Then** responde 409 y
   ninguno cambia.
8. **Given** un producto existente, **When** se edita con precio 0 o stock negativo, **Then** responde 422 y el
   producto no cambia.
9. **Given** un identificador que no existe o un producto desactivado, **When** se intenta editar, **Then** responde
   404.
10. **Given** «Gaseosa 400 ml» existe, **When** se crea «gaseosa 400 ML», **Then** responde 409 (decisión 002-b).

---

### User Story 3 - Ver qué productos están en stock bajo (Priority: P1)

El administrador consulta qué productos activos tienen un stock igual o menor a su mínimo para reabastecerlos.

**Why this priority**: Es la prueba P03 de la entrega y la base del aviso de stock bajo (spec 005) y de una herramienta
de Jarvis (spec 006).

**Independent Test**: Con la base de prueba recién cargada, se consulta el stock bajo y se reciben exactamente dos
productos.

**Acceptance Scenarios**:

1. **Given** la base de prueba recién cargada, **When** se consulta el stock bajo, **Then** devuelve exactamente
   «Papas 45 g» (stock 6, mínimo 8) y «Galletas» (stock 5, mínimo 10) (P03).
2. **Given** un producto con stock igual a su mínimo, **When** se consulta el stock bajo, **Then** aparece en la lista.
3. **Given** «Galletas» desactivado, **When** se consulta el stock bajo, **Then** solo aparece «Papas 45 g».

---

### User Story 4 - Buscar productos por nombre (Priority: P2)

El administrador escribe parte del nombre de un producto y ve solo los productos activos que coinciden, sin importar
mayúsculas o minúsculas.

**Why this priority**: Agiliza el inventario y la venta, pero la tienda puede operar mostrando el catálogo completo.

**Independent Test**: Con la base de prueba, se busca «gase» y se obtiene solo «Gaseosa 400 ml».

**Acceptance Scenarios**:

1. **Given** la base de prueba, **When** se busca «gase», **Then** devuelve solo «Gaseosa 400 ml».
2. **Given** la base de prueba, **When** se busca «AGUA», **Then** devuelve «Agua 600 ml».
3. **Given** la base de prueba, **When** se busca sin texto, **Then** devuelve los 6 productos activos.
4. **Given** la base de prueba, **When** se busca «xyz», **Then** devuelve una lista vacía con 200.
5. **Given** la base de prueba, **When** se busca «cafe», «CAFÉ», «galleta» o «gaseosas», **Then** devuelve
   «Café 250 g», «Café 250 g», «Galletas» y «Gaseosa 400 ml» respectivamente (decisión 002-a).

---

### User Story 5 - Desactivar un producto (Priority: P2)

El administrador retira un producto del catálogo sin borrarlo, para que no se pueda vender pero las ventas antiguas
sigan mostrando su nombre y precio.

**Why this priority**: Es una regla del proyecto (los productos no se borran), pero la demostración no depende de ella.

**Independent Test**: Se desactiva «Jugo 300 ml» y deja de aparecer en el catálogo y en la búsqueda.

**Acceptance Scenarios**:

1. **Given** «Jugo 300 ml» activo, **When** se desactiva, **Then** responde 204 sin contenido.
2. **Given** «Jugo 300 ml» desactivado, **When** se consulta el catálogo o se busca «jugo», **Then** no aparece.
3. **Given** un identificador que no existe o un producto ya desactivado, **When** se intenta desactivar, **Then**
   responde 404.

---

### User Story 6 - Cargar los productos de prueba (Priority: P1)

Un integrante ejecuta la carga de datos de prueba y obtiene siempre el mismo catálogo de 6 productos, listo para
verificar las cifras de la entrega.

**Why this priority**: Todas las pruebas con cifras exactas (P03 a P08) parten de este estado.

**Independent Test**: Se ejecuta la carga con reinicio dos veces seguidas y el catálogo queda idéntico.

**Acceptance Scenarios**:

1. **Given** cualquier estado de la base, **When** se ejecuta la carga con reinicio, **Then** el catálogo queda con los
   6 productos de la tabla de datos de prueba (Gaseosa 400 ml 24, Agua 600 ml 30, Papas 45 g 6, Chocolatina 40,
   Galletas 5, Café 250 g 12), con sus precios, categorías y mínimos.
2. **Given** la carga ejecutada dos veces seguidas, **When** se consulta el catálogo, **Then** no hay productos
   duplicados.

### Edge Cases

- Nombre que coincide con el de un producto desactivado: se rechaza con 409, porque los productos no se borran y el
  nombre sigue ocupado.
- Nombre vacío, de más de 80 caracteres, o categoría vacía o de más de 40: 422.
- Precio, stock o mínimo que no son números enteros (por ejemplo 2500.5 o «dos mil»): 422.
- Mínimo negativo: 422.
- Stock en 0: es válido y el producto aparece en stock bajo.
- Clave enviada con espacios internos o en otra mayúscula: se trata como incorrecta (401). Los espacios al inicio o al
  final los descarta el protocolo HTTP (decisión 002-g).
- Búsqueda con caracteres especiales (por ejemplo «%» o comillas): no provoca error; devuelve lo que coincida o vacío.
- Ruta de stock bajo frente a la ruta de un producto por identificador: consultar el stock bajo nunca se interpreta
  como un producto llamado «low-stock».

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Toda operación de productos MUST exigir la clave compartida de administrador y responder 401 si falta o
  es incorrecta; la ruta de salud MUST seguir sin clave.
- **FR-002**: El sistema MUST permitir crear un producto con nombre, categoría, precio, stock y mínimo (por defecto 5),
  y devolverlo con su identificador y estado activo.
- **FR-003**: El sistema MUST rechazar con 409 un nombre que ya use otro producto, activo o no, comparando sin
  distinguir mayúsculas ni tildes.
- **FR-004**: El sistema MUST rechazar con 422 precio menor o igual a 0, stock o mínimo negativos, y nombre o categoría
  vacíos o más largos de lo permitido (80 y 40 caracteres).
- **FR-005**: El sistema MUST permitir editar un producto activo con las mismas validaciones, y responder 404 si no
  existe o está desactivado.
- **FR-006**: El sistema MUST desactivar productos en lugar de borrarlos, respondiendo sin contenido; los desactivados
  MUST NOT aparecer en el catálogo, la búsqueda ni el stock bajo.
- **FR-007**: El catálogo MUST listar solo productos activos y permitir filtrar por parte del nombre sin distinguir
  mayúsculas, minúsculas ni tildes, y tolerando una «s» o «es» final en el texto buscado, ordenados por su
  identificador.
- **FR-008**: El sistema MUST listar como stock bajo los productos activos con stock menor o igual a su mínimo,
  ordenados por su identificador.
- **FR-009**: Los mensajes de error MUST estar en español.
- **FR-010**: Existe una carga de datos de prueba que, con reinicio, deja exactamente los 6 productos de referencia.
- **FR-011**: Los valores de dinero MUST manejarse en pesos colombianos como enteros.
- **FR-012**: Los contratos exactos (rutas, cuerpos y códigos) MUST ser los de `references/api.md` y
  `references/modelo-datos.md` de la skill `pos-jarvis`; el plan los copia.

### Key Entities

- **Producto**: artículo que vende la tienda. Atributos: identificador, nombre único (hasta 80 caracteres), categoría
  (hasta 40), precio en pesos enteros mayor que 0, stock entero no negativo, stock mínimo entero no negativo (por
  defecto 5) y estado activo o desactivado.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: P01, P02 y P03 pasan en el entorno publicado: sin clave 401, nombre repetido 409, stock bajo devuelve
  exactamente Papas 45 g y Galletas.
- **SC-002**: Crear un producto con precio 0 o con stock negativo responde 422 en el 100 % de los intentos y no deja
  ningún producto creado.
- **SC-003**: Tras la carga de datos de prueba, el catálogo tiene exactamente 6 productos activos con los valores de la
  tabla de referencia.
- **SC-004**: Un producto desactivado no aparece en ninguna consulta de catálogo, búsqueda ni stock bajo.

## Assumptions

- La clave de administrador es una sola, compartida por los dos integrantes (demostración académica); no hay usuarios
  ni roles.
- Un producto desactivado no se puede reactivar ni editar en esta entrega (fuera de alcance).
- El nombre se compara sin distinguir mayúsculas, tildes ni espacios repetidos: «gaseosa 400 ML» y «Gaseósa 400 ml»
  son el mismo nombre que «Gaseosa 400 ml». Al editar, conservar el propio nombre con otras mayúsculas no es
  conflicto (decisión 002-b).
- La edición reemplaza todos los datos del producto (se envían completos).
- La carga de datos de prueba también registra las 9 ventas del día, pero esa parte la define la spec 003; los stocks
  de la tabla ya tienen descontadas esas ventas.
- Las pruebas automáticas usan una base de datos separada de la de producción.
- Las pantallas de inventario son de la spec 004; esta spec solo cubre el comportamiento del backend.
