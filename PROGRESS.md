# PROGRESS — POS con Jarvis

Este archivo ya no lleva el estado para no duplicarlo. Dónde mirar:

- **Estado, decisiones y siguiente paso:**
  [`.claude/skills/pos-jarvis/references/estado.md`](.claude/skills/pos-jarvis/references/estado.md)
- **Tablero de specs y lista Hecho / Falta:** [`README.md`](README.md#hoja-de-ruta-las-specs)
- **Guía de despliegue paso a paso:** [`docs/despliegue.md`](docs/despliegue.md)
- **Qué hizo cada agente:** [`docs/agentes.md`](docs/agentes.md)

En corto (2026-12-08): código y pruebas locales de las specs 001 a 006 y de la 008 listos. El backend ahora es
**Spring Boot 4.2 / Java 21** (el enunciado lo exige); el FastAPI quedó como referencia en `referencia/backend-fastapi/`.
Nada desplegado todavía: siguiente paso, desplegar con [`docs/despliegue.md`](docs/despliegue.md) y, el miércoles 9
antes de presentar, `java -jar target\pos-backend.jar --seed --reset` contra producción. Entrega el miércoles 9 de
diciembre de 2026.
