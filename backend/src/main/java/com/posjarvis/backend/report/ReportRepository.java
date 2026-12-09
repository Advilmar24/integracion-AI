package com.posjarvis.backend.report;

import com.posjarvis.backend.report.ReportRecords.LowStockRow;
import com.posjarvis.backend.report.ReportRecords.TopProduct;
import java.time.OffsetDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class ReportRepository {

    public record PaymentTotal(long total, long count) {
    }

    private final NamedParameterJdbcTemplate jdbc;

    public ReportRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Map<String, PaymentTotal> totalsByPayment(OffsetDateTime start, OffsetDateTime end) {
        Map<String, PaymentTotal> map = new HashMap<>();
        jdbc.query("""
                SELECT payment_method, SUM(total) AS total, COUNT(*) AS count
                FROM sales WHERE created_at >= :start AND created_at < :end GROUP BY payment_method""",
                new MapSqlParameterSource("start", start).addValue("end", end),
                rs -> {
                    map.put(rs.getString("payment_method"),
                            new PaymentTotal(rs.getLong("total"), rs.getLong("count")));
                });
        return map;
    }

    public List<TopProduct> topProducts(OffsetDateTime start, OffsetDateTime end, int limit) {
        return jdbc.query("""
                SELECT p.name, SUM(si.quantity) AS units, SUM(si.subtotal) AS revenue
                FROM sale_items si JOIN sales s ON si.sale_id = s.id JOIN products p ON si.product_id = p.id
                WHERE s.created_at >= :start AND s.created_at < :end
                GROUP BY p.id, p.name
                ORDER BY units DESC, revenue DESC, p.name ASC
                LIMIT :limit""",
                new MapSqlParameterSource("start", start).addValue("end", end).addValue("limit", limit),
                (rs, i) -> new TopProduct(rs.getString("name"), rs.getLong("units"), rs.getLong("revenue")));
    }

    public List<LowStockRow> lowStock() {
        return jdbc.query(
                "SELECT id, name, stock, min_stock FROM products WHERE active AND stock <= min_stock ORDER BY id",
                (rs, i) -> new LowStockRow(rs.getInt("id"), rs.getString("name"), rs.getInt("stock"),
                        rs.getInt("min_stock")));
    }
}
