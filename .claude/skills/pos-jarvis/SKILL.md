---
name: pos-jarvis
description: Contexto del proyecto POS con Jarvis (punto de venta con inventario, agente de IA Jarvis con LangChain, correos con Cloudflare Worker y Resend, backend Spring Boot + PostgreSQL, agente FastAPI, React, SDD con Spec Kit, despliegue por CLI en Railway, Vercel y Cloudflare). Usar para cualquier tarea de este repo — specs, endpoints, ventas, seed, herramientas del agente, pantallas, worker, despliegue, pruebas o retomar el trabajo.
---

# POS con Jarvis: índice

Lee solo la referencia que la tarea necesita. No abras `docs/plan-maestro-v2.pdf`: todo lo útil está aquí.

| Si la tarea es... | Lee |
|---|---|
| Retomar / "¿qué sigue?" / cerrar una tarea / cronograma | `references/estado.md` |
| Escribir una spec, la constitution o las pruebas P01 a P14 | `references/specs.md` |
| Tablas, reglas de datos, datos de prueba y el seed (`java -jar target\pos-backend.jar --seed --reset`) | `references/modelo-datos.md` |
| Endpoints, JSON, códigos HTTP, flujo de la venta | `references/api.md` |
| Worker `notifier`, eventos y correo con Resend | `references/notificaciones.md` |
| Agente Jarvis, herramientas, prompt, modelo (Claude o Gemini) | `references/agente.md` |
| Pantallas React, estados, sesión, voz | `references/frontend.md` |
| Variables, ejecución local, despliegue por CLI, día de la demo | `references/despliegue.md` |

## Entrega (requisitos E1 a E6)
| ID | Requisito | Cómo se cumple | Evidencia |
|---|---|---|---|
| E1 | Backend con base de datos y frontend | Spring Boot, PostgreSQL y React (spec 008) | URL públicas |
| E2 | Despliegue total por CLI | Railway CLI, Vercel CLI y Wrangler | `docs/despliegue.md` |
| E3 | Serverless de Cloudflare que envíe correos | Worker `notifier` + Resend | Correo recibido |
| E4 | Agente de IA con ≥ 2 herramientas que lean datos del backend | Servicio `agent`, 4 herramientas | Chat con herramientas visibles |
| E5 | Desarrollo con SDD | GitHub Spec Kit | Carpeta `specs/` |
| E6 | Trabajo en parejas | Integrantes A y B | Historial de Git |

## Arquitectura
```
frontend (React, Vercel) ──REST + X-API-Key──▶ backend (Spring Boot, Railway) ──▶ PostgreSQL (Railway)
        │                                             │
        └──POST /chat + X-API-Key──▶ agent (FastAPI + LangChain, Railway) ──GET herramientas──▶ backend
                                              └──▶ API del modelo (Gemini o Claude)
backend ──webhook X-Webhook-Secret──▶ notifier (Cloudflare Worker) ──▶ Resend ──▶ correo
```
| Componente | Hace | No hace |
|---|---|---|
| frontend | Pantallas, carrito y chat | Calcular totales que se guarden, guardar secretos |
| backend | Reglas de negocio, datos y eventos | Llamar al modelo de IA |
| agent | Entender la pregunta, usar herramientas, redactar | Acceder a la base de datos |
| PostgreSQL | Persistir productos y ventas | Recibir conexiones del frontend o del agente |
| notifier | Validar el secreto y enviar el correo | Decidir cuándo notificar |

Backend en capas: controller → service → repository (Spring Boot, `NamedParameterJdbcTemplate`). Contrato
HTTP congelado por `contract-tests/` y por la referencia `referencia/backend-fastapi/`. Plan gratuito de Railway: hasta 3 servicios (backend, agent, Postgres).

## Requisitos
Funcionales: RF01 clave (sin clave 401) · RF02 CRUD productos · RF03 stock bajo (stock ≤ mínimo = «Bajo») · RF04 ventas
de varios productos, total del backend · RF05 descontar inventario · RF06 sin stock 409 y nada guardado · RF07 resumen
del día · RF08 tres correos · RF09 Jarvis en español con cifras iguales a la API · RF10 herramientas visibles · RF11
cambiar de modelo por variables · RF12 (opcional) voz es-CO.

No funcionales: RNF01 Jarvis < 8 s (meta) · RNF02 ningún secreto en repo ni navegador · RNF03 todo en español y legible
en proyector · RNF04 fallo de correo o IA no impide vender · RNF05 "hoy" en America/Bogota · RNF06 README permite
instalar y desplegar desde cero.

## Alcance
Incluye: clave única de administrador; productos (crear, editar, desactivar, buscar, stock bajo); ventas (carrito,
método de pago, cobro, descuento); resumen del día; chat de texto con Jarvis; correos de venta, stock bajo y resumen;
despliegue de todo. Opcional: voz. **Fuera:** roles y registro, facturación electrónica, impuestos, impresora,
datáfono, clientes, proveedores, compras, devoluciones, anulaciones, palabra de activación, ventas dictadas, varios
agentes, dominio propio, migraciones.

## Forma de trabajar (ahorro de tokens)
1. Antes de explorar mira `estado.md` y la referencia del tema. No releas lo que ya está en contexto.
2. Usa Grep/Glob dirigidos; no leas `node_modules/`, `.venv/`, `dist/`.
3. Respuestas cortas: qué cambió, dónde, cómo probarlo.
4. Al cerrar una tarea actualiza `estado.md` (1 o 2 líneas). Si se toma una decisión nueva, agrégala ahí y, si es
   regla, en `CLAUDE.md`.
5. Si una referencia contradice el código o la documentación oficial, avisa y corrige la referencia.
