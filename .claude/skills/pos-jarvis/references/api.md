# API del backend y flujo de la venta

Todo exige el encabezado `X-API-Key` (igual a la variable `API_KEY`), excepto `GET /health`. JSON; errores como
`{"detail": "mensaje en español"}`.

| Método | Ruta | Función | Spec |
|---|---|---|---|
| GET | `/health` | `{"status":"ok"}` | 001 |
| GET | `/api/products?name=` | Listar activos; filtro parcial sin distinguir mayúsculas | 002 |
| POST | `/api/products` | Crear | 002 |
| PUT | `/api/products/{id}` | Editar | 002 |
| DELETE | `/api/products/{id}` | Desactivar (204) | 002 |
| GET | `/api/products/low-stock` | Activos con stock ≤ mínimo | 002 |
| POST | `/api/sales` | Registrar venta | 003 |
| GET | `/api/sales?from=&to=` | Listar ventas | 003 |
| GET | `/api/summary/today` | Resumen del día | 003 |
| GET | `/api/reports/top-products?from=&to=&limit=` | Más vendidos; por defecto hoy y 5 | 003 |
| POST | `/api/notifications/daily-summary` | Enviar el resumen por correo (202) | 005 |

Backend en Spring Boot desde la spec 008, con este contrato **sin cambios**. Inventario completo (validaciones, textos
de cada 422, orden de errores, CORS, 404/405): `specs/008-backend-springboot/plan.md`; lo verifica `contract-tests/`.
`PUT`/`DELETE /api/products/low-stock` responden 422 «Datos inválidos: id debe ser un número entero».

## Ejemplos
```
POST /api/products
{ "name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 20, "min_stock": 5 }
201 → el mismo objeto con "id" y "active": true

POST /api/sales
{ "payment_method": "efectivo",
  "items": [ {"product_id": 1, "quantity": 2}, {"product_id": 3, "quantity": 1}, {"product_id": 4, "quantity": 3} ] }
201 → { "sale_id": 10, "total": 11700, "created_at": "2026-12-09T09:15:00-05:00",
        "low_stock": [ {"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8} ] }
409 → { "detail": "Stock insuficiente: Galletas (disponible 5)" }

GET /api/summary/today
200 → { "date": "2026-12-09", "total": 86400, "sales_count": 9, "low_stock_count": 2,
        "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200} }

GET /api/reports/top-products?limit=1
200 → [ {"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500} ]
```
`created_at` se devuelve en hora de Bogotá (-05:00). `by_payment` incluye los tres métodos aunque estén en 0. Sin
ventas: total 0 y sales_count 0.

## Códigos
200/201 correcto · 202 resumen aceptado para envío · 204 producto desactivado · 401 falta la clave o es incorrecta ·
404 producto inexistente o inactivo · 409 stock insuficiente o nombre repetido · 422 datos inválidos (precio ≤ 0,
stock < 0, carrito vacío, cantidad ≤ 0, método de pago no válido).

## Flujo de la venta
1. El frontend arma el carrito (productos y cantidades; **no envía precios**).
2. `POST /api/sales`: valida clave y formato (carrito no vacío, cantidades > 0).
3. Abre **una** transacción. Suma cantidades repetidas del mismo `product_id`. Por cada producto:
   ```sql
   UPDATE products SET stock = stock - :q
   WHERE id = :id AND active AND stock >= :q;   -- 0 filas: revertir todo → 409 (o 404 si no existe/inactivo)
   ```
4. Toma el precio de la base, calcula subtotales y total, guarda `sales` y `sale_items`, y confirma.
5. Responde 201 con total y productos que quedaron en stock bajo.
6. El frontend vacía el carrito y refresca el stock. Con 409 el carrito se conserva.
7. En segundo plano (hilo aparte, después del commit): avisa al notifier con el evento `sale` y, si hay productos
   en stock bajo, `low_stock`. Si falla, solo se registra en el log.

## Seguridad
- Comparar la clave en tiempo constante (`MessageDigest.isEqual`; en la referencia, `secrets.compare_digest`).
- CORS: `CORS_ORIGINS` separado por comas; por defecto `http://localhost:5173`. Permitir el encabezado `X-API-Key`.
- Consultas parametrizadas con `NamedParameterJdbcTemplate` (nunca concatenar texto en SQL).
