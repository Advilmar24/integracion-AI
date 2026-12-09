package com.posjarvis.backend.seed;

import com.posjarvis.backend.time.Dates;
import java.time.Duration;
import java.time.OffsetDateTime;
import java.time.ZonedDateTime;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;

public final class SeedData {

    public record SeedProduct(String name, String category, int price, int stock, int minStock) {
    }

    public record SeedSale(String paymentMethod, List<Map.Entry<String, Integer>> items, int total) {
    }

    public static final List<SeedProduct> PRODUCTS = List.of(
            new SeedProduct("Gaseosa 400 ml", "Bebidas", 2500, 24, 10),
            new SeedProduct("Agua 600 ml", "Bebidas", 1800, 30, 10),
            new SeedProduct("Papas 45 g", "Snacks", 2200, 6, 8),
            new SeedProduct("Chocolatina", "Dulces", 1500, 40, 15),
            new SeedProduct("Galletas", "Snacks", 1200, 5, 10),
            new SeedProduct("Café 250 g", "Despensa", 9800, 12, 4));

    public static final List<SeedSale> SALES = List.of(
            sale("efectivo", 8000, "Gaseosa 400 ml", 2, "Chocolatina", 2),
            sale("tarjeta", 9800, "Café 250 g", 1),
            sale("efectivo", 9300, "Gaseosa 400 ml", 3, "Agua 600 ml", 1),
            sale("transferencia", 10200, "Agua 600 ml", 2, "Papas 45 g", 3),
            sale("efectivo", 12200, "Café 250 g", 1, "Galletas", 2),
            sale("efectivo", 10000, "Gaseosa 400 ml", 4),
            sale("tarjeta", 6300, "Chocolatina", 3, "Agua 600 ml", 1),
            sale("transferencia", 12000, "Café 250 g", 1, "Papas 45 g", 1),
            sale("efectivo", 8600, "Gaseosa 400 ml", 2, "Agua 600 ml", 2));

    private SeedData() {
    }

    private static SeedSale sale(String paymentMethod, int total, Object... nameAndQty) {
        List<Map.Entry<String, Integer>> items = new java.util.ArrayList<>();
        for (int i = 0; i < nameAndQty.length; i += 2) {
            items.add(Map.entry((String) nameAndQty[i], (Integer) nameAndQty[i + 1]));
        }
        return new SeedSale(paymentMethod, List.copyOf(items), total);
    }

    public static void insertProducts(JdbcTemplate jdbc) {
        for (SeedProduct p : PRODUCTS) {
            jdbc.update("INSERT INTO products (name, category, price, stock, min_stock, active) "
                            + "VALUES (?, ?, ?, ?, ?, true)",
                    p.name(), p.category(), p.price(), p.stock(), p.minStock());
        }
    }

    /** Inserta las 9 ventas sin tocar el stock. {@code now} debe estar en hora de Bogotá. */
    public static int insertSales(JdbcTemplate jdbc, ZonedDateTime now) {
        now = now.withZoneSameInstant(Dates.BOGOTA);
        ZonedDateTime start = now.toLocalDate().atStartOfDay(Dates.BOGOTA);
        Duration span = Duration.between(start, now);
        int i = 1;
        for (SeedSale sale : SALES) {
            OffsetDateTime createdAt = start.plus(span.multipliedBy(i).dividedBy(10))
                    .truncatedTo(ChronoUnit.SECONDS).toOffsetDateTime();
            long total = 0;
            record Line(int productId, int quantity, int unitPrice, int subtotal) {
            }
            List<Line> lines = new java.util.ArrayList<>();
            for (Map.Entry<String, Integer> item : sale.items()) {
                Map<String, Object> row = jdbc.queryForMap("SELECT id, price FROM products WHERE name = ?",
                        item.getKey());
                int price = ((Number) row.get("price")).intValue();
                int subtotal = price * item.getValue();
                total += subtotal;
                lines.add(new Line(((Number) row.get("id")).intValue(), item.getValue(), price, subtotal));
            }
            if (total != sale.total()) {
                throw new IllegalStateException("Total de la venta " + i + ": " + total + " != " + sale.total());
            }
            Integer saleId = jdbc.queryForObject(
                    "INSERT INTO sales (created_at, total, payment_method) VALUES (?, ?, ?) RETURNING id",
                    Integer.class, createdAt, (int) total, sale.paymentMethod());
            for (Line l : lines) {
                jdbc.update("INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, subtotal) "
                        + "VALUES (?, ?, ?, ?, ?)", saleId, l.productId(), l.quantity(), l.unitPrice(), l.subtotal());
            }
            i++;
        }
        return SALES.size();
    }
}
