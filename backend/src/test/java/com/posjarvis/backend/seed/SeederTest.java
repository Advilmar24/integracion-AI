package com.posjarvis.backend.seed;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import com.posjarvis.backend.time.Dates;
import java.time.OffsetDateTime;
import java.time.ZonedDateTime;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class SeederTest extends ApiTestBase {

    @Autowired
    private Seeder seeder;

    private List<OffsetDateTime> times() {
        return jdbc.query("SELECT created_at FROM sales ORDER BY id",
                (rs, i) -> rs.getObject("created_at", OffsetDateTime.class));
    }

    private static String hhmmss(OffsetDateTime t) {
        return t.atZoneSameInstant(Dates.BOGOTA).toLocalTime().toString();
    }

    @Test
    void resetDosVecesDejaElMismoEstado() {
        assertThat(seeder.reset(FIXED_NOW)).isEqualTo(6);
        assertThat(seeder.reset(FIXED_NOW)).isEqualTo(6);

        assertThat(jdbc.queryForObject("SELECT count(*) FROM products", Long.class)).isEqualTo(6);
        assertThat(jdbc.queryForList("SELECT total FROM sales ORDER BY id", Integer.class))
                .containsExactly(8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM sale_items", Long.class)).isEqualTo(16);
        assertThat(jdbc.queryForObject("SELECT sum(total) FROM sales", Long.class)).isEqualTo(86400);
        assertThat(jdbc.queryForList("SELECT id FROM sales ORDER BY id", Integer.class))
                .containsExactly(1, 2, 3, 4, 5, 6, 7, 8, 9);
        List<OffsetDateTime> t = times();
        assertThat(hhmmss(t.get(0))).isEqualTo("00:55:30");
        assertThat(hhmmss(t.get(8))).isEqualTo("08:19:30");
        // el stock queda como la tabla de datos de prueba (sin descontar de nuevo)
        Map<String, Object> galletas = jdbc.queryForMap("SELECT stock, min_stock FROM products WHERE name = 'Galletas'");
        assertThat(galletas).containsEntry("stock", 5).containsEntry("min_stock", 10);
        assertThat(jdbc.queryForObject("SELECT stock FROM products WHERE name = 'Gaseosa 400 ml'", Integer.class))
                .isEqualTo(24);
    }

    @Test
    void ventasRepartidasDesdeMedianoche() {
        seeder.reset(ZonedDateTime.of(2026, 12, 9, 0, 5, 0, 0, Dates.BOGOTA));
        List<OffsetDateTime> t = times();
        assertThat(hhmmss(t.get(0))).isEqualTo("00:00:30");
        assertThat(hhmmss(t.get(1))).isEqualTo("00:01");
        assertThat(hhmmss(t.get(8))).isEqualTo("00:04:30");
    }

    @Test
    void justoDespuesDeMedianoche() {
        seeder.reset(ZonedDateTime.of(2026, 12, 9, 0, 0, 30, 0, Dates.BOGOTA));
        List<OffsetDateTime> t = times();
        assertThat(hhmmss(t.get(0))).isEqualTo("00:00:03");
        assertThat(hhmmss(t.get(8))).isEqualTo("00:00:27");
    }
}
