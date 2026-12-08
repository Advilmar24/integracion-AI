# Feature Specification: Esqueleto y despliegue

**Feature Branch**: `001-esqueleto-despliegue`

**Created**: 2026-12-06

**Status**: Aprobada (2026-12-06)

**Input**: User description: "Crear el esqueleto del POS con frontend, backend, agente y función de notificaciones,
cada uno publicado y verificable en una URL pública."

**Responsables**: A y B · **Depende de**: nada

**Implementación**: 🔄 16/19 tareas. Código probado en local ✅ · Despliegue (T017–T019) ⬜

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver que cada servicio está vivo (Priority: P1)

Un integrante del equipo abre la dirección pública del backend y la del agente y recibe una respuesta que confirma que
cada servicio está funcionando.

**Why this priority**: Es la base de todo lo demás. Sin servicios publicados no se puede cumplir la entrega, y
desplegar temprano reduce el mayor riesgo del proyecto.

**Independent Test**: Se abre la ruta de salud de cada servicio en un navegador y responde que está en orden.

**Acceptance Scenarios**:

1. **Given** el backend publicado, **When** se consulta su ruta de salud, **Then** responde que está en orden sin pedir
   clave.
2. **Given** el agente publicado, **When** se consulta su ruta de salud, **Then** responde que está en orden sin pedir
   clave.
3. **Given** el backend publicado y conectado a su base de datos, **When** arranca, **Then** no muestra errores de
   conexión.

---

### User Story 2 - Abrir la aplicación web (Priority: P1)

Un integrante abre la dirección pública de la aplicación web y ve la pantalla inicial de «Mi Tienda POS», que indica
si el backend y el agente responden.

**Why this priority**: Demuestra que el frontend está publicado y que puede comunicarse con los servicios (incluida la
regla de orígenes permitidos).

**Independent Test**: Se abre la URL web y se ve el estado de los dos servicios.

**Acceptance Scenarios**:

1. **Given** la aplicación web publicada, **When** se abre, **Then** muestra el nombre «Mi Tienda POS» y el estado
   «En línea» o «Sin conexión» de backend y agente.
2. **Given** la aplicación web publicada, **When** se recarga cualquier ruta, **Then** no aparece un error de página no
   encontrada.

---

### User Story 3 - Notificador publicado (Priority: P1)

Un integrante llama a la dirección pública del notificador y comprueba que existe y que rechaza solicitudes que no
traen el secreto compartido.

**Why this priority**: El requisito E3 exige una función serverless de Cloudflare; publicarla el primer día evita
sorpresas con cuentas y permisos.

**Independent Test**: Se envía una solicitud sin secreto y se recibe un rechazo por falta de autorización.

**Acceptance Scenarios**:

1. **Given** el notificador publicado, **When** recibe una consulta que no es un envío, **Then** responde «Método no
   permitido».
2. **Given** el notificador publicado, **When** recibe un envío sin el secreto correcto, **Then** responde «No
   autorizado».

---

### User Story 4 - Ejecutar y desplegar desde cero (Priority: P2)

Cualquiera de los dos integrantes sigue el README para ejecutar los cuatro componentes en su equipo y consulta
`docs/despliegue.md` para ver con qué comandos se publicó cada uno.

**Why this priority**: Cumple RNF06 y deja evidencia del requisito E2 (despliegue por CLI).

**Independent Test**: Un integrante que no escribió el código levanta todo en local siguiendo solo el README.

**Acceptance Scenarios**:

1. **Given** un equipo con las herramientas indicadas, **When** se siguen los pasos del README, **Then** los cuatro
   componentes corren en local.
2. **Given** el despliegue terminado, **When** se lee `docs/despliegue.md`, **Then** aparecen fecha, comandos, URL y
   resultado de cada componente, sin ninguna clave.

### Edge Cases

- La base de datos no está disponible al arrancar el backend: el error se ve en el registro y la ruta de salud sigue
  respondiendo (la base se verifica en specs posteriores).
- Un servicio del plan gratuito está dormido: la primera solicitud tarda más; la pantalla web muestra «Sin conexión»
  si no responde a tiempo y permite reintentar.
- La aplicación web se abre desde un origen no permitido: el navegador bloquea la llamada y la pantalla muestra «Sin
  conexión».

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El backend MUST exponer una ruta de salud pública que responda que el servicio está en orden.
- **FR-002**: El backend MUST conectarse a su base de datos a partir de una variable de entorno.
- **FR-003**: El agente MUST exponer una ruta de salud pública que responda que el servicio está en orden.
- **FR-004**: El notificador MUST rechazar con «Método no permitido» todo lo que no sea un envío y con «No autorizado»
  los envíos sin el secreto compartido.
- **FR-005**: La aplicación web MUST mostrar el nombre de la tienda y el estado de backend y agente, y permitir
  reintentar.
- **FR-006**: La aplicación web MUST soportar recargar cualquier ruta sin error.
- **FR-007**: Backend y agente MUST aceptar solicitudes solo de los orígenes configurados.
- **FR-008**: Ningún secreto MUST aparecer en el repositorio ni en el código que llega al navegador; cada componente
  MUST tener un archivo de ejemplo de variables sin valores reales.
- **FR-009**: Los cuatro componentes MUST publicarse solo por línea de comandos y quedar registrados en
  `docs/despliegue.md`.
- **FR-010**: El README MUST explicar cómo ejecutar los cuatro componentes en local.

### Key Entities

No aplica: esta spec no crea datos de negocio.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Las cuatro direcciones públicas (web, backend, agente y notificador) responden el mismo día del
  despliegue.
- **SC-002**: La pantalla web muestra «En línea» para backend y agente en menos de 10 segundos con los servicios
  despiertos.
- **SC-003**: Un integrante que no escribió el código levanta los cuatro componentes en local en menos de 20 minutos
  siguiendo solo el README.
- **SC-004**: Una búsqueda de claves en el repositorio y en el sitio publicado no encuentra ninguna.

## Assumptions

- Los dos integrantes ya tienen cuentas en GitHub, Railway, Vercel, Cloudflare y Resend, y hacen ellos mismos el inicio
  de sesión en cada herramienta de línea de comandos.
- El plan gratuito de Railway admite tres servicios en un proyecto (backend, agente y base de datos).
- En esta spec el notificador todavía no envía correos; eso es de la spec 005.
- En esta spec el agente todavía no usa un modelo de IA; eso es de la spec 006.
- En esta spec la base de datos no tiene tablas de negocio; las crean las specs 002 y 003.
