package com.posjarvis.backend.sale;

import com.posjarvis.backend.sale.SaleRecords.SaleItemOut;
import com.posjarvis.backend.sale.SaleRecords.SaleOut;
import com.posjarvis.backend.time.Dates;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class SaleRepository {

    public record ProductState(long id, String name, int stock, boolean active) {
    }

    public record Updated(int id, String name, int price, int stock, int minStock) {
    }

    public record Current(String name, int stock, boolean active) {
    }

    private final NamedParameterJdbcTemplate jdbc;

    public SaleRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Map<Long, ProductState> findStates(Collection<Long> ids) {
        if (ids.isEmpty()) {
            return Map.of();
        }
        List<ProductState> rows = jdbc.query(
                "SELECT id, name, stock, active FROM products WHERE id IN (:ids)",
                new MapSqlParameterSource("ids", ids),
                (rs, i) -> new ProductState(rs.getLong("id"), rs.getString("name"), rs.getInt("stock"),
                        rs.getBoolean("active")));
        Map<Long, ProductState> map = new java.util.HashMap<>();
        rows.forEach(r -> map.put(r.id(), r));
        return map;
    }

    /** Lista vacía = 0 filas (stock insuficiente o producto inactivo). */
    public List<Updated> decrementStock(long id, long q) {
        return jdbc.query("""
                UPDATE products SET stock = stock - :q
                WHERE id = :id AND active AND stock >= :q
                RETURNING id, name, price, stock, min_stock""",
                new MapSqlParameterSource("q", q).addValue("id", id),
                (rs, i) -> new Updated(rs.getInt("id"), rs.getString("name"), rs.getInt("price"),
                        rs.getInt("stock"), rs.getInt("min_stock")));
    }

    public Optional<Current> findCurrent(long id) {
        return jdbc.query("SELECT name, stock, active FROM products WHERE id = :id",
                new MapSqlParameterSource("id", id),
                (rs, i) -> new Current(rs.getString("name"), rs.getInt("stock"), rs.getBoolean("active")))
                .stream().findFirst();
    }

    public int insertSale(OffsetDateTime createdAt, long total, String paymentMethod) {
        Integer id = jdbc.queryForObject(
                "INSERT INTO sales (created_at, total, payment_method) "
                        + "VALUES (:created_at, :total, :payment_method) RETURNING id",
                new MapSqlParameterSource("created_at", createdAt).addValue("total", total)
                        .addValue("payment_method", paymentMethod),
                Integer.class);
        return id;
    }

    public void insertItem(int saleId, int productId, int quantity, int unitPrice, long subtotal) {
        jdbc.update("""
                INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, subtotal)
                VALUES (:sale_id, :product_id, :quantity, :unit_price, :subtotal)""",
                new MapSqlParameterSource("sale_id", saleId).addValue("product_id", productId)
                        .addValue("quantity", quantity).addValue("unit_price", unitPrice)
                        .addValue("subtotal", subtotal));
    }

    public List<SaleOut> listBetween(OffsetDateTime start, OffsetDateTime end) {
        List<SaleOut> result = new ArrayList<>();
        jdbc.query("""
                SELECT s.id, s.created_at, s.total, s.payment_method, si.product_id, p.name AS product_name,
                       si.quantity, si.unit_price, si.subtotal
                FROM sales s JOIN sale_items si ON si.sale_id = s.id JOIN products p ON p.id = si.product_id
                WHERE s.created_at >= :start AND s.created_at < :end
                ORDER BY s.created_at, s.id, si.id""",
                new MapSqlParameterSource("start", start).addValue("end", end),
                rs -> {
                    int id = rs.getInt("id");
                    SaleOut last = result.isEmpty() ? null : result.get(result.size() - 1);
                    if (last == null || last.id() != id) {
                        last = new SaleOut(id,
                                Dates.toBogotaIso(rs.getObject("created_at", OffsetDateTime.class)),
                                rs.getInt("total"), rs.getString("payment_method"), new ArrayList<>());
                        result.add(last);
                    }
                    last.items().add(new SaleItemOut(rs.getInt("product_id"), rs.getString("product_name"),
                            rs.getInt("quantity"), rs.getInt("unit_price"), rs.getInt("subtotal")));
                });
        return result;
    }
}
