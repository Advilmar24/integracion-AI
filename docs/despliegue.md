# Evidencia de despliegue

Todo se publica por línea de comandos (requisito E2). Aquí se anotan la fecha, el comando, la URL resultante y el
resultado de cada paso. **Nunca escribir claves ni secretos en este archivo.**

## URL públicas

| Componente | URL | Verificación |
|---|---|---|
| backend | _pendiente_ | `GET /health` → `{"status":"ok"}` |
| agent | _pendiente_ | `GET /health` → `{"status":"ok"}` |
| notifier | _pendiente_ | `GET` → 405 · `POST` sin secreto → 401 |
| frontend | _pendiente_ | Pantalla «Mi Tienda POS» con los servicios «En línea» |

## Registro

| Fecha | Spec | Componente | Comando | Resultado |
|---|---|---|---|---|
| | | | | |

## Capturas

_Se agregan al verificar cada spec._
