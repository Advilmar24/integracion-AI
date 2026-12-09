# Feature Specification: Backend en Spring Boot con el mismo contrato

**Feature Branch**: `008-backend-springboot`

**Created**: 2026-12-08

**Status**: Aprobada (aprobada por Advilmar24 el 2026-12-08; falta la revisión de DiegoA-01 en el PR). Decisiones 008-a a 008-o propuestas en [plan.md](./plan.md).

**Input**: "El enunciado del instructor exige el backend en Spring Boot con base de datos. Reescribir solo el backend
en Spring Boot hoy, sin cambiar el frontend, el agente ni el Worker."

**Responsables**: A y B (dos pistas en paralelo) + C (pruebas de contrato) · **Depende de**: 002, 003 y 005 (su
comportamiento es la referencia)

**Implementación**: ✅ Código y pruebas locales (2026-12-08) · ⬜ Despliegue

## Contexto

El requisito E1 del enunciado real dice «backend en **Spring Boot** con base de datos y frontend». El plan maestro lo
había resuelto con FastAPI y las specs 002, 003 y 005 ya están implementadas y probadas así (270 pruebas). Esta spec
**no cambia ningún comportamiento**: cambia la tecnología del backend y exige que todo lo que hoy ven el frontend, el
agente Jarvis y el Worker siga exactamente igual (mismas rutas, mismos JSON, mismos códigos y mismos mensajes). El
backend de FastAPI se conserva como referencia del contrato en `referencia/backend-fastapi/`.

## User Scenarios & Testing *(mandatory)*

Todos los escenarios con cifras parten de la base de prueba recién cargada (6 productos y 9 ventas de hoy, ver
`references/modelo-datos.md`) y usan la clave correcta, salvo que se diga otra cosa.

### User Story 1 - El resto del sistema no nota el cambio (Priority: P1)

El frontend, el agente Jarvis y el Worker siguen funcionando contra el nuevo backend sin tocar una línea de su código
ni de su configuración (solo cambia la URL si cambia el servidor).

**Why this priority**: Es la condición para cumplir E1 sin rehacer el resto un día antes de la entrega.

**Independent Test**: La misma batería de pruebas de contrato de caja negra pasa completa contra el backend anterior y
contra el nuevo.

**Acceptance Scenarios**:

1. **Given** la batería de contrato, **When** se ejecuta contra el backend de referencia (FastAPI), **Then** pasa
   completa (esto valida la batería).
2. **Given** la misma batería sin cambios, **When** se ejecuta contra el backend nuevo, **Then** pasa completa.
3. **Given** el backend nuevo encendido en el puerto 8000, **When** se abren el frontend y el agente locales con su
   configuración actual, **Then** el acceso con clave, el resumen ($86.400 · 9 ventas · 2 en stock bajo), el
   inventario, la venta y Jarvis funcionan igual que el 2026-12-08 (ver `references/estado.md`).
4. **Given** la rama terminada, **When** se compara con `main`, **Then** no hay cambios en `frontend/`, `agent/` ni
   `worker/`.

---

### User Story 2 - Las reglas de oro se cumplen igual (Priority: P1)

La venta sigue siendo una sola transacción con descuento condicional, el total lo calcula el backend, «hoy» es el día
de Colombia, los productos se desactivan y el correo se avisa después de confirmar sin poder revertir la venta.

**Why this priority**: Son las pruebas P04 a P10 de la entrega y la constitution (principio VI).

**Independent Test**: Se vende 10 × Galletas con stock 5: responde 409 «Stock insuficiente: Galletas (disponible 5)» y
nada cambia; luego la venta de demostración responde 201 con total 11700.

**Acceptance Scenarios**:

1. **Given** Gaseosa 400 ml con stock 24, **When** se venden 2 en efectivo, **Then** 201 con total 5000 y stock 22 (P04).
2. **Given** Galletas con stock 5, **When** se intenta vender 10, o 2 Gaseosas y 10 Galletas en la misma venta,
   **Then** 409 con «Stock insuficiente: Galletas (disponible 5)» y ningún stock ni venta cambia (P05, P06).
3. **Given** la base de prueba, **When** se registra la venta de demostración, **Then** 201 con `sale_id` 10, total
   11700, `created_at` de hoy con `-05:00` y `low_stock` con Papas 45 g (5/8); el día queda en $98.100 y 10 ventas (P08).
4. **Given** dos ventas simultáneas de 3 Galletas con stock 5, **When** llegan a la vez, **Then** una responde 201, la
   otra 409 y el stock final es 2.
5. **Given** el Worker caído o lento (más de 5 s), **When** se vende, **Then** la venta responde 201 sin esperar al
   Worker y queda guardada (P10).
6. **Given** una venta confirmada, **When** el backend avisa al Worker, **Then** envía `sale` y, si quedó algún
   producto de la venta en stock bajo, `low_stock`, con `X-Webhook-Secret` y los `data` exactos de
   `references/notificaciones.md`.
7. **Given** a las 19:30 de Bogotá (00:30 UTC del día siguiente), **When** se pide el resumen, **Then** cuenta la venta
   en el día de Colombia.

---

### User Story 3 - Datos de demostración con un comando (Priority: P1)

La persona carga los 6 productos y las 9 ventas de hoy con un solo comando del backend nuevo, en local y contra la
base de producción.

**Why this priority**: La demostración del miércoles empieza con ese reinicio.

**Independent Test**: Tras el comando, el resumen da $86.400, 9 ventas, efectivo 48100, tarjeta 16100, transferencia
22200, 2 productos en stock bajo, y el más vendido es Gaseosa 400 ml con 11 unidades y 27500.

**Acceptance Scenarios**:

1. **Given** cualquier estado de la base, **When** se ejecuta el comando con reinicio, **Then** quedan exactamente los
   6 productos y las 9 ventas de `references/modelo-datos.md`, con hora de hoy en Bogotá anterior a la carga.
2. **Given** el comando sin la opción de reinicio, **When** se ejecuta, **Then** muestra el uso y no toca la base.

---

### User Story 4 - Despliegue preparado (Priority: P2)

El backend nuevo queda listo para publicarse en Railway por CLI con el mismo comando y las mismas variables que el
anterior; el despliegue lo hace el `desplegador` después.

**Independent Test**: La imagen del backend se construye en local y responde `/health` con `{"status":"ok"}`.

**Acceptance Scenarios**:

1. **Given** el backend nuevo, **When** se construye su imagen con Docker en local, **Then** termina sin errores.
2. **Given** la imagen en marcha con las variables de `.env.example`, **When** se pide `/health`, **Then** 200
   `{"status":"ok"}` sin clave.

### Edge Cases

- Clave ausente, vacía, distinta o con caracteres no ASCII → 401, incluso si además los datos son inválidos.
- Cuerpo que no es JSON, JSON que no es objeto, cuerpo vacío → 422 con los mensajes del contrato.
- Números con decimales, textos o booleanos donde se espera un entero → 422 «… debe ser un número entero».
- Ruta inexistente → 404 `{"detail":"Not Found"}`; método no permitido → 405 `{"detail":"Method Not Allowed"}`.
- El total de la venta supera 2.147.483.647 → 422 y nada cambia.
- Producto desactivado durante la venta → 404 «Producto no encontrado (id N)» y nada cambia.
- El servidor corre en UTC: los días siguen siendo de Bogotá.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El backend MUST responder cada ruta, método, parámetro, campo JSON, código HTTP y mensaje de error
  exactamente como el inventario de contrato de [plan.md](./plan.md#inventario-del-contrato-http-fuente-de-verdad).
- **FR-002**: El backend MUST exigir la clave en todas las rutas `/api/**` y no en `/health`, antes de validar datos.
- **FR-003**: El backend MUST registrar cada venta en una sola transacción con el descuento condicional por producto,
  sumar cantidades repetidas, tomar los precios de la base y revertir todo ante cualquier fallo.
- **FR-004**: El backend MUST calcular «hoy» y los rangos de fechas con America/Bogota leyendo un único reloj.
- **FR-005**: El backend MUST avisar al Worker después de confirmar la venta y en segundo plano, con 5 s de espera
  máxima, sin reintentos, sin registrar el secreto y sin afectar la respuesta ni la venta.
- **FR-006**: El backend MUST leer las mismas variables de entorno que el anterior (`DATABASE_URL` en formato
  `postgresql://…`, `API_KEY`, `NOTIFIER_URL`, `WEBHOOK_SECRET`, `CORS_ORIGINS`, `PORT`).
- **FR-007**: El backend MUST crear sus tablas al arrancar si no existen, con el mismo esquema que el anterior.
- **FR-008**: El backend MUST ofrecer el comando de datos de demostración con reinicio.
- **FR-009**: Las pruebas de contrato MUST poder ejecutarse contra cualquier backend por su URL.
- **FR-010**: El proyecto MUST NOT cambiar `frontend/`, `agent/` ni `worker/`, ni agregar rutas, campos o reglas.

### Key Entities

Las mismas de las specs 002 y 003: producto, venta y línea de venta (`references/modelo-datos.md`). Sin cambios.

## Success Criteria *(mandatory)*

- **SC-001**: La batería de contrato pasa al 100 % contra el backend de referencia y contra el nuevo, sin pruebas
  omitidas en la corrida final.
- **SC-002**: Las pruebas automáticas propias del backend nuevo pasan al 100 %, incluidas la venta transaccional, la
  concurrencia, la búsqueda, los días de Bogotá y el aviso al Worker.
- **SC-003**: Cero archivos cambiados en `frontend/`, `agent/` y `worker/`.
- **SC-004**: Con el comando de datos, las cifras son exactamente $86.400 / 9 / 48100 / 16100 / 22200 / 2 /
  Gaseosa 11 u y 27500; tras la venta de demostración, $98.100 / 10.
- **SC-005**: La imagen del backend se construye y responde `/health` en local.

## Assumptions

- PostgreSQL local en Docker (`pos-db`), con bases `pos`, `pos_test` y las nuevas `pos_b_test` y `pos_contract`.
- Java 21, Maven 3.9 y Docker disponibles en el equipo; Railway construye con el `Dockerfile`.
- El agente Jarvis sigue en Python (FastAPI + LangChain): el enunciado no restringe su tecnología.
- El despliegue real y la edición de `docs/despliegue.md` y `README.md` quedan fuera de esta spec (los hace el
  orquestador o el `desplegador` con la lista del plan).
