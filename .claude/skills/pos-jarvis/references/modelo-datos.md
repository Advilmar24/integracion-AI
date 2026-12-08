# Modelo de datos y datos de prueba

## Tablas (se crean al arrancar con `Base.metadata.create_all`; sin migraciones)
```sql
CREATE TABLE products (
  id SERIAL PRIMARY KEY,
  name VARCHAR(80) NOT NULL UNIQUE,
  category VARCHAR(40) NOT NULL,
  price INTEGER NOT NULL CHECK (price > 0),
  stock INTEGER NOT NULL CHECK (stock >= 0),
  min_stock INTEGER NOT NULL DEFAULT 5 CHECK (min_stock >= 0),
  active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE sales (
  id SERIAL PRIMARY KEY,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  total INTEGER NOT NULL CHECK (total > 0),
  payment_method VARCHAR(20) NOT NULL
    CHECK (payment_method IN ('efectivo','tarjeta','transferencia'))
);
CREATE TABLE sale_items (
  id SERIAL PRIMARY KEY,
  sale_id INTEGER NOT NULL REFERENCES sales(id),
  product_id INTEGER NOT NULL REFERENCES products(id),
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  unit_price INTEGER NOT NULL,
  subtotal INTEGER NOT NULL
);
```
Relaciones: `sales` 1:N `sale_items`; `products` 1:N `sale_items`.

## Reglas
- Valores en pesos colombianos, enteros.
- Los productos no se borran: `DELETE /api/products/{id}` pone `active = false`.
- `unit_price` conserva el precio del momento de la venta.
- Límites del día en America/Bogota aunque el servidor use UTC: `inicio = hoy 00:00 Bogotá`, `fin = mañana 00:00
  Bogotá`, comparados con `created_at` (TIMESTAMPTZ).
- Stock bajo: producto activo con `stock <= min_stock`.

## Datos de prueba (ficticios)
`seed.py` inserta los productos **con el stock de la tabla (ya descontado)** y registra las 9 ventas directamente, sin
volver a descontar ni enviar correos.

| id | Producto | Categoría | Precio | Stock | Mínimo | Estado |
|---|---|---|---|---|---|---|
| 1 | Gaseosa 400 ml | Bebidas | 2500 | 24 | 10 | OK |
| 2 | Agua 600 ml | Bebidas | 1800 | 30 | 10 | OK |
| 3 | Papas 45 g | Snacks | 2200 | 6 | 8 | Bajo |
| 4 | Chocolatina | Dulces | 1500 | 40 | 15 | OK |
| 5 | Galletas | Snacks | 1200 | 5 | 10 | Bajo |
| 6 | Café 250 g | Despensa | 9800 | 12 | 4 | OK |

Ventas iniciales del día:
| # | Detalle | Pago | Total |
|---|---|---|---|
| 1 | 2 × Gaseosa 400 ml, 2 × Chocolatina | efectivo | 8000 |
| 2 | 1 × Café 250 g | tarjeta | 9800 |
| 3 | 3 × Gaseosa 400 ml, 1 × Agua 600 ml | efectivo | 9300 |
| 4 | 2 × Agua 600 ml, 3 × Papas 45 g | transferencia | 10200 |
| 5 | 1 × Café 250 g, 2 × Galletas | efectivo | 12200 |
| 6 | 4 × Gaseosa 400 ml | efectivo | 10000 |
| 7 | 3 × Chocolatina, 1 × Agua 600 ml | tarjeta | 6300 |
| 8 | 1 × Café 250 g, 1 × Papas 45 g | transferencia | 12000 |
| 9 | 2 × Gaseosa 400 ml, 2 × Agua 600 ml | efectivo | 8600 |

Totales: **$86.400 en 9 ventas**. Efectivo 48100, tarjeta 16100, transferencia 22200. Más vendido: Gaseosa 400 ml,
11 unidades, revenue 27500.

Venta de la demostración: 2 × Gaseosa (5000, stock 24→22), 1 × Papas (2200, 6→5), 3 × Chocolatina (4500, 40→37).
Total **11700**; el día queda en **$98.100 y 10 ventas**. Deja Papas en stock bajo (evento `low_stock`).

## `seed.py`
```
python seed.py --reset   # borra, recrea y carga con la fecha de hoy
```
- Las 9 ventas quedan con la fecha de hoy (Bogotá) y horas anteriores al momento de la carga.
- **Cuidado (decisión pendiente de la spec 003):** si se ejecuta muy temprano, "horas anteriores" puede caer en el día
  anterior y el total no daría 86400. Propuesta: repartir las ventas entre las 00:01 de hoy (Bogotá) y el momento de
  la carga, o usar minutos anteriores en vez de horas.
- Ejecutarlo el mismo día de la presentación, contra producción con `DATABASE_PUBLIC_URL`.
- Las pruebas automáticas usan una base separada de la de producción.
