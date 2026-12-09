# SDD: constitution, specs y pruebas

## Spec Kit
Requiere Python ≥ 3.11 y uv. Dentro del repositorio:
```
py -3.12 -m pip install --user git+https://github.com/github/spec-kit.git   # en este equipo el .exe lo bloquea Windows; correr como módulo
specify init --here --integration claude --script ps   # verificado 2026-12-06
```
Comandos: `/speckit.constitution`, `/speckit.specify`, `/speckit.clarify`, `/speckit.plan`, `/speckit.tasks`,
`/speckit.implement` (según la versión pueden escribirse `/speckit-...`). La constitution se crea una vez.

## Texto para la constitution
1. Simplicidad: lo mínimo que cumpla E1 a E6. No ampliar el alcance.
2. Ninguna funcionalidad sin spec y criterios de aceptación.
3. Capas separadas y contratos de API explícitos.
4. El agente solo lee datos a través de la API del backend.
5. Secretos fuera del repositorio y del navegador.
6. Pruebas obligatorias para la venta transaccional y las herramientas.
7. Desplegar por CLI en cada incremento y documentarlo.
8. Interfaz y mensajes en español.

Reglas: la spec describe comportamiento (tecnología en el plan); resolver clarify antes de planear; el otro
integrante aprueba la spec; si cambia el comportamiento se actualiza primero la spec; una spec termina cuando sus
criterios pasan desplegada.

## Las specs
| Spec | Responsable | Depende de | Objetivo |
|---|---|---|---|
| 001 Esqueleto y despliegue | A y B | — | Cuatro componentes publicados desde el primer día |
| 002 Productos e inventario | A | 001 | Administrar el catálogo |
| 003 Ventas | A | 002 | Vender sin dejar datos inconsistentes |
| 004 Frontend del POS | B | 002 y 003 | Operar la tienda desde el navegador |
| 005 Notificaciones por correo | B | 003 y 004 | Avisar los eventos importantes |
| 006 Agente Jarvis | A | 003 y 004 | Consultar el negocio en lenguaje natural |
| 007 Voz (opcional) | B | 006 desplegada | Preguntar hablando |

### 001 · Esqueleto y despliegue
Incluye: repositorio, `/health` en backend y agent, PostgreSQL, Worker mínimo y frontend inicial.
Aceptación: las cuatro URL responden; todo desplegado por CLI y anotado en `docs/despliegue.md`; el README explica
cómo ejecutar en local.
specify: «Crear el esqueleto del POS con frontend, backend, agente y función de notificaciones, cada uno publicado y
verificable en una URL pública.»

### 002 · Productos e inventario
Incluye: validación de la clave, tabla products, CRUD, búsqueda, stock bajo y productos de prueba.
Aceptación: sin clave 401; nombre repetido 409; precio cero o stock negativo 422; low-stock devuelve Papas 45 g y
Galletas.
specify: «Como administrador quiero crear, editar, buscar y desactivar productos y ver cuáles están en su stock mínimo
o por debajo.»

### 003 · Ventas
Incluye: ventas, detalle, transacción, resumen, más vendidos y las 9 ventas de prueba.
Aceptación: la venta de demostración deja el día en $98.100 y 10 ventas; si un producto no alcanza, 409 y ningún
cambio; el día se calcula con la hora de Colombia.
specify: «Como administrador quiero registrar ventas de varios productos que descuenten inventario y consultar el
resumen del día y lo más vendido.»

### 004 · Frontend del POS
Incluye: acceso, inventario, venta, carrito y resumen del día (puede empezar con respuestas simuladas).
Aceptación: se completa una venta de principio a fin; stock y resumen se actualizan; se manejan carga, vacío y error.
specify: «Crear las pantallas de acceso, inventario y venta, con carrito y resumen del día, claras para proyectar y en
español.»

### 005 · Notificaciones por correo
Incluye: Worker, envío desde el backend, endpoint y botón de resumen.
Aceptación: llegan `sale`, `low_stock` y `daily_summary`; secreto incorrecto 401; con el Worker caído la venta se
guarda igual.
specify: «Enviar un correo al registrar una venta, cuando un producto quede en stock bajo y cuando el administrador
pida el resumen del día.»

### 006 · Agente Jarvis
Incluye: servicio agent, 4 herramientas, `POST /chat` y pantalla de chat.
Aceptación: cada herramienta responde su pregunta de ejemplo con datos correctos; se muestran las herramientas
usadas; rechaza temas ajenos y no inventa productos; funciona con el modelo principal y el de respaldo.
specify: «Como administrador quiero preguntar en español por las ventas y el inventario y recibir respuestas basadas
solo en datos del sistema.»

### 007 · Voz (opcional)
Incluye: micrófono, transcripción visible y lectura de la respuesta.
Aceptación: funciona en Chrome o Edge desde la URL pública; si falla, se puede escribir.
specify: «Permitir hacer la pregunta a Jarvis por voz y escuchar la respuesta, conservando la opción de escribir.»

## Pruebas (P01 a P14)
| ID | Prueba | Esperado | Spec |
|---|---|---|---|
| P01 | Llamar la API sin clave | 401 | 002 |
| P02 | Crear producto con nombre repetido | 409 | 002 |
| P03 | Consultar stock bajo | Papas 45 g y Galletas | 002 |
| P04 | Vender 2 gaseosas con stock 24 | Stock 22 | 003 |
| P05 | Vender 10 galletas con stock 5 | 409; stock 5 | 003 |
| P06 | Venta mixta con un producto insuficiente | No se guarda nada | 003 |
| P07 | Resumen tras cargar los datos | $86.400 y 9 ventas | 003 |
| P08 | Venta de demostración | $98.100 y 10 ventas | 003 y 004 |
| P09 | Correos de venta, stock bajo y resumen | Los tres llegan | 005 |
| P10 | Vender con el Worker no disponible | La venta se guarda | 005 |
| P11 | Las cuatro preguntas de ejemplo | Herramienta y datos correctos | 006 |
| P12 | Pregunta ajena o producto inexistente | No inventa | 006 |
| P13 | Cambiar de modelo | Mismas cifras | 006 |
| P14 | Recargar una página en Vercel | No da error | 004 |

Antes de cada caso con cifras exactas: `java -jar target\pos-backend.jar --seed --reset` (desde `backend/`). Las pruebas automáticas usan una base separada.

Terminado = E1 a E6 demostrables en las URL públicas, P01 a P14 aprobadas, dos ensayos completos sin errores, README,
`docs/despliegue.md` y `specs/` al día.
