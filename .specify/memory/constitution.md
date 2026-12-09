<!--
Sync Impact Report
- Versión: 1.0.0 → 1.1.0 (enmienda MINOR, 2026-12-08; propuesta por el arquitecto en la spec 008; aprobada por Advilmar24 el 2026-12-08; falta la revisión de DiegoA-01 en el PR).
- Motivo: el enunciado real del instructor exige el backend en Spring Boot (E1); el plan maestro lo había resuelto con
  FastAPI. Cambia solo la tecnología del backend; el comportamiento y los contratos no cambian.
- Principios modificados: III (las capas del backend se nombran «controlador → servicio → repositorio»).
- Secciones modificadas: Restricciones del proyecto (stack: backend en Java 21 + Spring Boot; el agente sigue en
  Python 3.12 + FastAPI + LangChain).
- Plantillas revisadas: plan-template.md ✅, spec-template.md ✅, tasks-template.md ✅ (sin cambios necesarios).
- Pendientes: README, docs/despliegue.md y .claude/agents/ los actualiza el orquestador (lista en
  specs/008-backend-springboot/plan.md).

Historial
- 1.0.0 (2026-12-06): principios I a VIII desde el plan maestro v2.0 (sección 20).
-->

# Constitution de POS con Jarvis

## Principios

### I. Simplicidad
Se construye lo mínimo que cumpla los requisitos de la entrega E1 a E6 (backend con base de datos y frontend,
despliegue por CLI, serverless de Cloudflare que envía correos, agente de IA con al menos dos herramientas, SDD y
trabajo en parejas). No se amplía el alcance: roles, facturación, clientes, proveedores, devoluciones, migraciones y
dominio propio quedan fuera. La voz es opcional y solo entra si las specs 001 a 006 están desplegadas.

### II. Ninguna funcionalidad sin spec
Toda funcionalidad parte de una spec con criterios de aceptación verificables. Sin spec, plan y tareas aprobados por la
pareja no se implementa.

### III. Capas separadas y contratos explícitos
El backend se organiza en controlador → servicio → repositorio. Los contratos de la API, del webhook del notificador y
del servicio del agente se escriben antes de programar y no se cambian sin actualizar la spec. El backend calcula
totales y valida reglas; el frontend no guarda cálculos propios.

### IV. El agente solo lee a través de la API
El agente de IA consulta datos exclusivamente por HTTP contra el backend, con herramientas de solo lectura. Nunca se
conecta a la base de datos, nunca modifica ventas ni inventario y nunca inventa cifras: toda cifra viene de una
herramienta. Un fallo del agente o del correo no impide vender.

### V. Secretos fuera del repositorio y del navegador
Claves de administrador, secretos de webhook y claves de proveedores viven solo en variables de entorno de cada
plataforma o en archivos locales ignorados por Git. Ninguna clave va en el código, en variables `VITE_*`, en una spec
ni en la documentación de despliegue. Cada componente desplegable tiene un `.env.example` sin valores reales.

### VI. Pruebas obligatorias donde hay riesgo (NO NEGOCIABLE)
La venta transaccional (descuento de inventario, rechazo sin cambios por falta de stock, cálculo del día en hora de
Colombia) y las herramientas del agente llevan pruebas automáticas que pasan antes de dar una tarea por terminada.
Las pruebas usan una base de datos separada de la de producción.

### VII. Desplegar por CLI en cada incremento
Cada spec termina cuando sus criterios de aceptación pasan en el entorno desplegado. El despliegue se hace solo con
Railway CLI, Vercel CLI y Wrangler, y cada uno se registra en `docs/despliegue.md` (fecha, comando, URL y resultado).

### VIII. Interfaz y mensajes en español
Pantallas, mensajes de error de la API, correos y respuestas del agente están en español y son legibles en un
proyector. El código y los nombres técnicos van en inglés.

## Restricciones del proyecto
- Stack: Java 21 con Spring Boot y PostgreSQL (backend), Python 3.12 con FastAPI y LangChain (agente), React con Vite
  (frontend), Cloudflare Workers en TypeScript (notificador) y Resend (correo).
- Dinero en pesos colombianos como enteros. Productos que no se borran, se desactivan.
- "Hoy" se calcula con la zona America/Bogota aunque el servidor use UTC.
- Solo datos ficticios. Una clave compartida de administrador basta para esta demostración académica.
- Entrega única: miércoles 9 de diciembre de 2026.

## Flujo de trabajo
1. Orden por spec: specify → clarify (si hay dudas) → plan → tasks → implement.
2. La spec describe comportamiento; las tecnologías van en el plan.
3. Las preguntas de clarify se resuelven antes de planear.
4. El otro integrante aprueba la spec antes de implementar.
5. Si cambia el comportamiento, primero se actualiza la spec.
6. Una rama por spec y un pull request revisado por el otro integrante. Solo las personas hacen commit y push.

## Gobierno
Esta constitution prevalece sobre cualquier otra práctica del proyecto. Cambiarla requiere el acuerdo de los dos
integrantes y una nota en el Sync Impact Report con la nueva versión. Todo plan pasa el "Constitution Check" antes de
implementar, y toda revisión de pull request verifica que se cumplan estos principios. La guía de trabajo diaria está
en `CLAUDE.md`, `AGENTS.md` y la skill `pos-jarvis`.

**Versión**: 1.1.0 | **Ratificada**: 2026-12-06 | **Última enmienda**: 2026-12-08
