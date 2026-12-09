# Guion de la presentación: POS con Jarvis

Miércoles 9 de diciembre de 2026. Duración estimada: **12 minutos** de demo y 3 de preguntas; si el instructor da
otro tiempo, recortar primero la parte 5 (SDD y agentes) a un minuto.

- **A** = Advilmar24 (esqueleto 001, correos 005, Jarvis 006, despliegue).
- **B** = DiegoA-01 (productos 002, ventas 003, pantallas 004).

Cada uno presenta lo que construyó: así las preguntas técnicas caen en quien conoce el código.

## Antes de empezar (30 min antes)

| ✔ | Qué | Por qué |
|---|---|---|
| ☐ | `java -jar target\pos-backend.jar --seed --reset` contra producción (paso 1 de `docs/despliegue.md`) | Las cifras $86.400 / 9 ventas son de *hoy*; con datos de ayer Jarvis dice $0 |
| ☐ | Abrir `<URL_BACKEND>/health` y `<URL_AGENT>/health` 10 min antes | Railway duerme los servicios; la primera petición tarda |
| ☐ | Entrar en `<URL_WEB>` con la clave y hacer **una pregunta** a Jarvis (sin vender) | Despierta el modelo y confirma que la clave de IA funciona |
| ☐ | Abrir la bandeja del correo de Resend en otra pestaña (y la carpeta de spam) | Mostrar los correos en vivo |
| ☐ | Pestañas preparadas: web (Vender), correo, GitHub (`specs/`), `docs/despliegue.md` | No buscar nada en vivo |
| ☐ | Cerrar `.env`, gestores de contraseñas y terminales con claves | La pantalla se proyecta |
| ☐ | Zoom del navegador al 100 % (o 110 %), modo oscuro apagado | Legible desde el fondo |
| ☐ | Video de respaldo grabado y a mano | Plan B si falla internet o un servicio |

## 1. Qué es (A · 1 min)

> «Hicimos un punto de venta para una tienda de barrio: inventario, ventas, correos automáticos y Jarvis, un asistente
> de IA que responde preguntas del negocio consultando los datos reales. Todo está publicado en la nube por línea de
> comandos y se construyó con desarrollo guiado por especificaciones.»

Mostrar el diagrama de arquitectura del README: frontend en Vercel, backend y agente en Railway, PostgreSQL, Worker en
Cloudflare con Resend. Una frase por pieza.

## 2. Inventario (B · 2 min) — E1

1. Pestaña **Inventario**: tabla con estado «Bajo» en Papas 45 g y Galletas.
2. Buscar `cafe` (sin tilde) → aparece Café 250 g. *«La búsqueda ignora tildes, mayúsculas y plurales.»*
3. «+ Nuevo producto» con nombre `gaseosa 400 ml` → `Ya existe un producto…` (P02). Cancelar.

> No crear ni desactivar productos en vivo: cambia los datos de la demo.

## 3. Venta (B · 3 min) — E1, reglas de oro

1. Pestaña **Jarvis**: `$86.400`, `9` ventas, `2` productos bajos (P07).
2. **Vender**: agregar 10 Galletas → «Cobrar» → `Stock insuficiente: Galletas (disponible 5)` (P05).
   > *«El backend valida el stock dentro de una transacción: o se guarda toda la venta o nada. El total también lo
   > calcula el backend; el del carrito es solo de referencia.»*
3. Quitar Galletas. Venta de demostración: **2 Gaseosa 400 ml + 1 Papas 45 g + 3 Chocolatina**, Efectivo →
   «Cobrar» → `Venta 10 registrada`, `$11.700`, `Quedaron en stock bajo: Papas 45 g (5)` (P04, P08).
4. **Jarvis** → `$98.100`, `10` ventas.

## 4. Correos (A · 2 min) — E3

1. Pestaña del correo: ya llegaron **«Venta #10 por $11.700»** (con el detalle) y **«Stock bajo: 1 producto»**
   (Papas 45 g).
2. En **Jarvis**, botón **«Enviar resumen»** → mensaje en pantalla → a los segundos llega **«Resumen del día 2026-12-09:
   $98.100 en 10 ventas»** con la lista de productos bajos.
   > *«El backend avisa a un Worker de Cloudflare con un secreto compartido, y el Worker envía el correo con Resend. Si
   > el Worker falla, la venta se guarda igual: el correo va después del commit.»*

## 5. Jarvis (A · 3 min) — E4

Hacer estas preguntas **en este orden** y señalar la línea «Herramienta: …» bajo cada respuesta:

| Pregunta | Respuesta esperada (después de la venta 10) | Herramienta |
|---|---|---|
| ¿Cuánto hemos vendido hoy? | $98.100 en 10 ventas | `ventas_del_dia` |
| ¿Qué productos se están agotando? | Papas 45 g (5) y Galletas (5) | `productos_con_stock_bajo` |
| ¿Cuántas gaseosas quedan? | Gaseosa 400 ml: 22 | `consultar_stock` |
| ¿Cuál es el producto más vendido hoy? | Gaseosa 400 ml (13 unidades) | `productos_mas_vendidos` |
| ¿Quién ganó el mundial de 2022? | Dice claramente que no es una pregunta del negocio (P12) | ninguna |

> *«Jarvis es un agente de LangChain con cuatro herramientas que solo consultan el backend por HTTP: no puede vender
> ni cambiar productos. Las cifras salen de la base, no del modelo; por eso no inventa.»*

Si hay tiempo (P13): *«El modelo se cambia con una variable; con Claude en vez de Gemini da las mismas cifras.»*

## 6. Cómo se construyó (A y B · 1 min) — E2, E5, E6

- **SDD (E5):** mostrar `specs/` en GitHub: cada función tiene `spec.md` → `plan.md` → `tasks.md`, con las decisiones
  registradas (por ejemplo 003-a…, 006-k).
- **Agentes de Claude Code:** `.claude/agents/` (arquitecto, programador, desplegador, explore) y su registro de
  trabajo en `docs/agentes.md`.
- **Despliegue por CLI (E2):** `docs/despliegue.md` con los comandos y el registro.
- **Parejas (E6):** historial de Git con commits de los dos y el pull request revisado.

## 7. Cierre (B · 30 s)

> «En resumen: inventario y ventas seguras, correos automáticos desde Cloudflare y un asistente que responde con
> datos reales. Gracias; ¿preguntas?»

## Si algo falla en vivo

| Síntoma | Qué hacer (sin depurar en público) |
|---|---|
| La web no carga o «No se pudo conectar…» | «Reintentar»; si sigue, abrir `<URL_BACKEND>/health`, esperar 20 s y reintentar. Si no, video |
| Jarvis: «no está disponible por ahora» | «Reintentar» una vez; si sigue, decir que el modelo externo no responde, mostrar el video de esa parte y destacar que la venta sigue funcionando (la tienda no depende de la IA) |
| Jarvis da una cifra rara | Comparar en vivo con la tarjeta del resumen; explicar que la cifra viene de la herramienta mostrada |
| No llega el correo | Revisar spam; si no está, seguir y volver a mirar al final (Resend puede tardar 1–2 min) |
| Las cifras no son $86.400 / 9 | El seed no se corrió hoy: no corregir en vivo; decir «estos son los datos de hoy» y seguir |
| Se cae internet | Video de respaldo completo |

## Preguntas probables

| Pregunta | Respuesta corta | Quién |
|---|---|---|
| ¿Qué pasa si dos cajeros venden lo último a la vez? | Cada producto se descuenta con un `UPDATE … WHERE stock >= cantidad` dentro de la transacción: solo uno gana, el otro recibe 409 | B |
| ¿Por qué el total lo calcula el backend? | El navegador no es confiable: alguien podría cambiar el precio en DevTools | B |
| ¿Dónde están las claves? | En variables de Railway y secretos de Cloudflare; nunca en el código ni en el navegador (solo URL en `VITE_*`) | A |
| ¿Jarvis puede borrar o vender? | No: sus herramientas solo hacen GET al backend | A |
| ¿Cómo se evita que invente? | Las instrucciones le obligan a usar una herramienta para cualquier cifra; ante preguntas ajenas lo dice | A |
| ¿Por qué un Worker y no enviar el correo desde el backend? | Lo pide la entrega (E3) y separa responsabilidades: si el correo falla, la venta no se afecta | A |
| ¿Qué es SDD / Spec Kit? | Escribir primero la especificación y el plan, y programar a partir de las tareas; las decisiones quedan registradas | B |
| ¿Qué hicieron los agentes de IA? | Redactaron planes, programaron y revisaron siguiendo las specs; las decisiones y aprobaciones fueron nuestras | A y B |
| ¿Por qué «hoy» es de Bogotá? | Los servidores están en UTC; sin eso, las ventas de la noche contarían para el día siguiente | B |

## Ensayos

- [ ] Ensayo 1 completo en producción, cronometrado (al terminar: el seed del paso 1).
- [ ] Ensayo 2 completo sin errores (al terminar: el seed del paso 1).
- [ ] Grabar el video de respaldo en uno de los ensayos.
