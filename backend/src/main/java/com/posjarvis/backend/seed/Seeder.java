package com.posjarvis.backend.seed;

import com.posjarvis.backend.config.SchemaInitializer;
import java.time.ZonedDateTime;
import javax.sql.DataSource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

@Component
public class Seeder {

    private final JdbcTemplate jdbc;
    private final SchemaInitializer schema;
    private final TransactionTemplate tx;

    public Seeder(DataSource dataSource, SchemaInitializer schema, PlatformTransactionManager txManager) {
        this.jdbc = new JdbcTemplate(dataSource);
        this.schema = schema;
        this.tx = new TransactionTemplate(txManager);
    }

    /** Borra todo, recrea las tablas y carga productos y ventas. Devuelve la cantidad de productos. */
    public int reset(ZonedDateTime now) {
        tx.executeWithoutResult(status -> {
            jdbc.execute("DROP TABLE IF EXISTS sale_items, sales, products CASCADE");
            schema.createTables();
            SeedData.insertProducts(jdbc);
            SeedData.insertSales(jdbc, now);
        });
        return SeedData.PRODUCTS.size();
    }
}
