package com.posjarvis.backend.support;

import java.time.ZonedDateTime;
import org.springframework.jdbc.core.JdbcTemplate;

/** Cuerpos y ayudantes de datos compartidos por las pruebas de ventas y reportes. */
public final class SaleFixtures {

    public static final String DEMO = "{\"payment_method\":\"efectivo\",\"items\":["
            + "{\"product_id\":1,\"quantity\":2},{\"product_id\":3,\"quantity\":1},{\"product_id\":4,\"quantity\":3}]}";

    private SaleFixtures() {
    }

    /** venta(1, 2, 5, 3) = ids y cantidades alternados. */
    public static String venta(String paymentMethod, long... pairs) {
        StringBuilder sb = new StringBuilder("{\"payment_method\":\"" + paymentMethod + "\",\"items\":[");
        for (int i = 0; i < pairs.length; i += 2) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append("{\"product_id\":").append(pairs[i]).append(",\"quantity\":").append(pairs[i + 1]).append('}');
        }
        return sb.append("]}").toString();
    }

    public static String venta(long... pairs) {
        return venta("efectivo", pairs);
    }

    /** Inserta una venta de una línea con la hora dada; devuelve el id. */
    public static int addSale(JdbcTemplate jdbc, ZonedDateTime at, int productId, int quantity, int unitPrice,
                              String method) {
        int subtotal = quantity * unitPrice;
        Integer id = jdbc.queryForObject(
                "INSERT INTO sales (created_at, total, payment_method) VALUES (?, ?, ?) RETURNING id",
                Integer.class, at.toOffsetDateTime(), subtotal, method);
        jdbc.update("INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, subtotal) "
                + "VALUES (?, ?, ?, ?, ?)", id, productId, quantity, unitPrice, subtotal);
        return id;
    }
}
