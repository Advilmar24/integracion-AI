# Frontend (React + Vite + React Router + CSS Modules)

Estructura: `frontend/src/` con `pages/`, `components/`, `api/`, `hooks/`. Peticiones con `fetch`. Variables:
`VITE_API_URL` y `VITE_AGENT_URL` (solo URL, nunca claves).

## Pantallas
Barra superior: «Mi Tienda POS» · Inventario · Vender · Jarvis.

1. **Acceso:** pide la clave y la valida con `GET /api/summary/today`. Si responde 200, guarda la clave en
   `sessionStorage` y entra. Si 401, mensaje y no entra.
2. **Inventario:** buscador, botón «+ Nuevo producto», tabla Producto · Categoría · Precio · Stock · Estado (OK / Bajo).
   Crear, editar y desactivar.
3. **Vender:** buscador, tarjetas de producto (nombre, precio, stock, botón +), carrito con cantidades y subtotales,
   TOTAL, selector de pago (Efectivo, Tarjeta, Transferencia) y botón «Cobrar». El total mostrado es de referencia; el
   que vale es el que devuelve el backend. Con 409 se muestra el mensaje y el carrito se conserva.
4. **Jarvis y resumen del día:** tarjetas «Vendido hoy», «Ventas hoy», «Productos bajos»; botón «Enviar resumen»; chat
   con la pregunta, la respuesta y debajo «Herramienta: ventas_del_dia». Campo «Escribe tu pregunta...» y «Enviar».

## Estados que toda pantalla cubre
| Estado | Comportamiento |
|---|---|
| Cargando | Indicador visible; en el chat «Pensando...» |
| Vacío | Mensaje que explica qué hacer |
| Error | Mensaje en español y opción de reintentar |
| Clave inválida (401) | Volver a la pantalla de acceso |
| Éxito | Confirmación y datos actualizados |

## Reglas
- Pesos con formato colombiano: `new Intl.NumberFormat('es-CO', {style:'currency', currency:'COP',
  maximumFractionDigits:0})`.
- Legible en proyector: letra grande, buen contraste.
- La spec 004 puede empezar con respuestas simuladas según `api.md`.
- `frontend/vercel.json` para que recargar no dé error (P14):
  `{ "rewrites": [ { "source": "/(.*)", "destination": "/index.html" } ] }`

## Voz (spec 007, opcional)
Botón de micrófono con `SpeechRecognition` en `es-CO` y lectura con `speechSynthesis`. Chrome o Edge, HTTPS (Vercel).
Transcripción visible; el campo de texto siempre disponible.
