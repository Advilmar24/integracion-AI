package com.posjarvis.backend.report;

import static com.posjarvis.backend.support.SaleFixtures.DEMO;
import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import com.posjarvis.backend.support.SaleFixtures;
import com.posjarvis.backend.time.Dates;
import java.time.Instant;
import java.time.ZonedDateTime;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

class ReportApiTest extends ApiTestBase {

    private static final JsonMapper JSON = JsonMapper.builder().build();
    private static final String SUMMARY = "/api/summary/today";
    private static final String TOP = "/api/reports/top-products";
    private static final String TOP5 = "[{\"name\":\"Gaseosa 400 ml\",\"units\":11,\"revenue\":27500},"
            + "{\"name\":\"Agua 600 ml\",\"units\":6,\"revenue\":10800},"
            + "{\"name\":\"Chocolatina\",\"units\":5,\"revenue\":7500},"
            + "{\"name\":\"Papas 45 g\",\"units\":4,\"revenue\":8800},"
            + "{\"name\":\"Café 250 g\",\"units\":3,\"revenue\":29400}]";

    private ZonedDateTime bogota(int d, int h, int m, int s) {
        return ZonedDateTime.of(2026, 12, d, h, m, s, 0, Dates.BOGOTA);
    }

    private String ok(MvcResult r) throws Exception {
        assertThat(r.getResponse().getStatus()).isEqualTo(200);
        return body(r);
    }

    @Test
    void resumenTrasCargarDatos_p07() throws Exception {
        seedSales();
        assertThat(ok(get(SUMMARY))).isEqualTo("{\"date\":\"2026-12-09\",\"total\":86400,\"sales_count\":9,"
                + "\"low_stock_count\":2,\"by_payment\":{\"efectivo\":48100,\"tarjeta\":16100,\"transferencia\":22200}}");
    }

    @Test
    void demoDejaElDiaEn98100_p08() throws Exception {
        seedSales();
        assertThat(post("/api/sales", DEMO).getResponse().getStatus()).isEqualTo(201);
        assertThat(ok(get(SUMMARY))).isEqualTo("{\"date\":\"2026-12-09\",\"total\":98100,\"sales_count\":10,"
                + "\"low_stock_count\":2,\"by_payment\":{\"efectivo\":59800,\"tarjeta\":16100,\"transferencia\":22200}}");
    }

    @Test
    void resumenSinVentasEnCero() throws Exception {
        assertThat(ok(get(SUMMARY))).isEqualTo("{\"date\":\"2026-12-09\",\"total\":0,\"sales_count\":0,"
                + "\"low_stock_count\":2,\"by_payment\":{\"efectivo\":0,\"tarjeta\":0,\"transferencia\":0}}");
    }

    @Test
    void resumenDeOtroDia() throws Exception {
        seedSales();
        clock.set(bogota(10, 10, 0, 0));
        JsonNode b = JSON.readTree(ok(get(SUMMARY)));
        assertThat(b.get("date").stringValue()).isEqualTo("2026-12-10");
        assertThat(b.get("total").asLong()).isZero();
        assertThat(b.get("sales_count").asLong()).isZero();
    }

    @Test
    void bordesDelDia() throws Exception {
        clock.set(bogota(9, 12, 0, 0));
        SaleFixtures.addSale(jdbc, bogota(8, 23, 59, 59), 2, 1, 1000, "efectivo");
        SaleFixtures.addSale(jdbc, bogota(9, 0, 0, 0), 2, 1, 2000, "efectivo");
        SaleFixtures.addSale(jdbc, bogota(9, 19, 30, 0), 2, 1, 4000, "efectivo");
        SaleFixtures.addSale(jdbc, bogota(9, 23, 59, 59), 2, 1, 8000, "efectivo");
        SaleFixtures.addSale(jdbc, bogota(10, 0, 0, 0), 2, 1, 16000, "efectivo");
        JsonNode b = JSON.readTree(ok(get(SUMMARY)));
        assertThat(b.get("total").asLong()).isEqualTo(14000);
        assertThat(b.get("sales_count").asLong()).isEqualTo(3);
    }

    @Test
    void fechaDeColombiaAunqueUtcSeaOtroDia() throws Exception {
        clock.set(Instant.parse("2026-12-10T03:00:00Z").atZone(Dates.BOGOTA));
        assertThat(JSON.readTree(ok(get(SUMMARY))).get("date").stringValue()).isEqualTo("2026-12-09");
    }

    @Test
    void lowStockCountSoloActivos() throws Exception {
        jdbc.update("UPDATE products SET active = false WHERE id = 5");
        assertThat(JSON.readTree(ok(get(SUMMARY))).get("low_stock_count").asInt()).isEqualTo(1);
    }

    @Test
    void byPaymentSiempreTresClaves() throws Exception {
        SaleFixtures.addSale(jdbc, FIXED_NOW.minusHours(1), 2, 1, 1800, "tarjeta");
        assertThat(JSON.readTree(ok(get(SUMMARY))).get("by_payment").toString())
                .isEqualTo("{\"efectivo\":0,\"tarjeta\":1800,\"transferencia\":0}");
    }

    @Test
    void topLimit1() throws Exception {
        seedSales();
        assertThat(ok(get(TOP, Map.of("limit", "1"))))
                .isEqualTo("[{\"name\":\"Gaseosa 400 ml\",\"units\":11,\"revenue\":27500}]");
    }

    @Test
    void topPorDefecto5() throws Exception {
        seedSales();
        assertThat(ok(get(TOP))).isEqualTo(TOP5);
    }

    @Test
    void topLimit10IncluyeGalletas() throws Exception {
        seedSales();
        JsonNode b = JSON.readTree(ok(get(TOP, Map.of("limit", "10"))));
        assertThat(b.size()).isEqualTo(6);
        assertThat(b.get(5).toString()).isEqualTo("{\"name\":\"Galletas\",\"units\":2,\"revenue\":2400}");
    }

    @Test
    void topDespuesDeDemo() throws Exception {
        seedSales();
        assertThat(post("/api/sales", DEMO).getResponse().getStatus()).isEqualTo(201);
        assertThat(ok(get(TOP, Map.of("limit", "1"))))
                .isEqualTo("[{\"name\":\"Gaseosa 400 ml\",\"units\":13,\"revenue\":32500}]");
        assertThat(ok(get(TOP))).isEqualTo("[{\"name\":\"Gaseosa 400 ml\",\"units\":13,\"revenue\":32500},"
                + "{\"name\":\"Chocolatina\",\"units\":8,\"revenue\":12000},"
                + "{\"name\":\"Agua 600 ml\",\"units\":6,\"revenue\":10800},"
                + "{\"name\":\"Papas 45 g\",\"units\":5,\"revenue\":11000},"
                + "{\"name\":\"Café 250 g\",\"units\":3,\"revenue\":29400}]");
    }

    @Test
    void topRangoSinVentas() throws Exception {
        seedSales();
        assertThat(ok(get(TOP, Map.of("from", "2026-12-08", "to", "2026-12-08")))).isEqualTo("[]");
    }

    @Test
    void topDesempate() throws Exception {
        SaleFixtures.addSale(jdbc, FIXED_NOW.minusHours(1), 1, 2, 1000, "efectivo");
        SaleFixtures.addSale(jdbc, FIXED_NOW.minusHours(1), 2, 2, 1000, "efectivo");
        SaleFixtures.addSale(jdbc, FIXED_NOW.minusHours(1), 4, 2, 1500, "efectivo");
        assertThat(ok(get(TOP))).isEqualTo("[{\"name\":\"Chocolatina\",\"units\":2,\"revenue\":3000},"
                + "{\"name\":\"Agua 600 ml\",\"units\":2,\"revenue\":2000},"
                + "{\"name\":\"Gaseosa 400 ml\",\"units\":2,\"revenue\":2000}]");
    }

    @Test
    void topIncluyeInactivos() throws Exception {
        seedSales();
        jdbc.update("UPDATE products SET active = false WHERE id = 1");
        assertThat(ok(get(TOP, Map.of("limit", "1"))))
                .isEqualTo("[{\"name\":\"Gaseosa 400 ml\",\"units\":11,\"revenue\":27500}]");
    }

    @Test
    void topDesdeFechaHastaHoy() throws Exception {
        seedSales();
        assertThat(ok(get(TOP, Map.of("from", "2026-12-01")))).isEqualTo(TOP5);
    }

    @ParameterizedTest
    @ValueSource(strings = {" 5", "+3", "1.0"})
    void topLimitLaxoValido(String limit) throws Exception {
        seedSales();
        ok(get(TOP, Map.of("limit", limit)));
    }

    static Stream<Arguments> limitInvalido() {
        String ge1 = "límite debe ser mayor o igual que 1";
        return Stream.of(Arguments.of("0", ge1), Arguments.of("-3", ge1),
                Arguments.of("51", "límite debe ser menor o igual que 50"),
                Arguments.of("abc", "límite debe ser un número entero"),
                Arguments.of("", "límite debe ser un número entero"),
                Arguments.of("1.5", "límite debe ser un número entero"));
    }

    @ParameterizedTest
    @MethodSource("limitInvalido")
    void topLimitInvalido422(String limit, String detail) throws Exception {
        MvcResult r = get(TOP, Map.of("limit", limit));
        assertThat(r.getResponse().getStatus()).isEqualTo(422);
        assertThat(body(r)).isEqualTo("{\"detail\":\"Datos inválidos: " + detail + "\"}");
    }

    @Test
    void limiteSeValidaAntesQueLasFechas() throws Exception {
        MvcResult r = get(TOP, Map.of("limit", "0", "from", "x"));
        assertThat(body(r)).isEqualTo("{\"detail\":\"Datos inválidos: límite debe ser mayor o igual que 1\"}");
    }

    static Stream<Arguments> fechasInvalidas() {
        return Stream.of(
                Arguments.of(Map.of("from", "hoy"), "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"),
                Arguments.of(Map.of("to", "09/12/2026"), "Datos inválidos: fecha final debe tener el formato AAAA-MM-DD"),
                Arguments.of(Map.of("from", "2026-12-10", "to", "2026-12-09"),
                        "Datos inválidos: la fecha inicial no puede ser posterior a la final"),
                Arguments.of(Map.of("to", "2026-12-08"),
                        "Datos inválidos: la fecha inicial no puede ser posterior a la final"));
    }

    @ParameterizedTest
    @MethodSource("fechasInvalidas")
    void topFechasInvalidas422(Map<String, String> params, String detail) throws Exception {
        MvcResult r = get(TOP, params);
        assertThat(r.getResponse().getStatus()).isEqualTo(422);
        assertThat(body(r)).isEqualTo("{\"detail\":\"" + detail + "\"}");
    }
}
