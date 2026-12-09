package com.posjarvis.backend.product;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class ProductRepository {

    private static final String COLUMNS = "id, name, category, price, stock, min_stock, active";

    private static final RowMapper<Product> MAPPER = (rs, i) -> new Product(
            rs.getInt("id"), rs.getString("name"), rs.getString("category"), rs.getInt("price"),
            rs.getInt("stock"), rs.getInt("min_stock"), rs.getBoolean("active"));

    private final NamedParameterJdbcTemplate jdbc;

    public ProductRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<Product> listActive() {
        return jdbc.query("SELECT " + COLUMNS + " FROM products WHERE active ORDER BY id", MAPPER);
    }

    public List<Product> listAll() {
        return jdbc.query("SELECT " + COLUMNS + " FROM products ORDER BY id", MAPPER);
    }

    public List<Product> listLowStock() {
        return jdbc.query("SELECT " + COLUMNS + " FROM products WHERE active AND stock <= min_stock ORDER BY id",
                MAPPER);
    }

    public Optional<Product> findById(long id) {
        return jdbc.query("SELECT " + COLUMNS + " FROM products WHERE id = :id", Map.of("id", id), MAPPER)
                .stream().findFirst();
    }

    public Product insert(ProductInput in) {
        return jdbc.queryForObject(
                "INSERT INTO products (name, category, price, stock, min_stock, active) "
                        + "VALUES (:name, :category, :price, :stock, :min_stock, true) RETURNING " + COLUMNS,
                params(in), MAPPER);
    }

    public Product update(long id, ProductInput in) {
        return jdbc.queryForObject(
                "UPDATE products SET name = :name, category = :category, price = :price, stock = :stock, "
                        + "min_stock = :min_stock WHERE id = :id RETURNING " + COLUMNS,
                params(in).addValue("id", id), MAPPER);
    }

    public int deactivate(long id) {
        return jdbc.update("UPDATE products SET active = false WHERE id = :id AND active", Map.of("id", id));
    }

    private static MapSqlParameterSource params(ProductInput in) {
        return new MapSqlParameterSource()
                .addValue("name", in.name())
                .addValue("category", in.category())
                .addValue("price", in.price())
                .addValue("stock", in.stock())
                .addValue("min_stock", in.minStock());
    }
}
