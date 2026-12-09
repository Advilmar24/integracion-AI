package com.posjarvis.backend.sale;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import com.posjarvis.backend.support.SaleFixtures;
import com.posjarvis.backend.time.Dates;
import java.time.ZonedDateTime;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

class SaleListTest extends ApiTestBase {

    private static final JsonMapper JSON = JsonMapper.builder().build();
    private static final String URL = "/api/sales";

    private JsonNode list(MvcResult r) throws Exception {
        assertThat(r.getResponse().getStatus()).isEqualTo(200);
        return JSON.readTree(body(r));
    }

    @Test
    void listaVentasDeHoy() throws Exception {
        seedSales();
        JsonNode sales = list(get(URL));
        assertThat(sales.size()).isEqualTo(9);
        List<Long> ids = sales.valueStream().map(s -> s.get("id").asLong()).toList();
        assertThat(ids).containsExactly(1L, 2L, 3L, 4L, 5L, 6L, 7L, 8L, 9L);
        assertThat(sales.valueStream().map(s -> s.get("total").asInt()).toList())
                .containsExactly(8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600);
        assertThat(sales.valueStream().map(s -> s.get("payment_method").stringValue()).toList()).containsExactly(
                "efectivo", "tarjeta", "efectivo", "transferencia", "efectivo", "efectivo", "tarjeta",
                "transferencia", "efectivo");
        assertThat(sales.get(0).get("created_at").stringValue()).isEqualTo("2026-12-09T00:55:30-05:00");
        assertThat(sales.get(8).get("created_at").stringValue()).isEqualTo("2026-12-09T08:19:30-05:00");
    }

    @Test
    void detalleVenta1() throws Exception {
        seedSales();
        JsonNode first = list(get(URL)).get(0);
        assertThat(first.get("items").toString()).isEqualTo(
                "[{\"product_id\":1,\"product_name\":\"Gaseosa 400 ml\",\"quantity\":2,\"unit_price\":2500,"
                        + "\"subtotal\":5000},{\"product_id\":4,\"product_name\":\"Chocolatina\",\"quantity\":2,"
                        + "\"unit_price\":1500,\"subtotal\":3000}]");
    }

    @Test
    void precioConservado() throws Exception {
        assertThat(post(URL, SaleFixtures.venta(1, 2)).getResponse().getStatus()).isEqualTo(201);
        assertThat(put("/api/products/1",
                "{\"name\":\"Gaseosa 400 ml\",\"category\":\"Bebidas\",\"price\":2700,\"stock\":22,\"min_stock\":10}")
                .getResponse().getStatus()).isEqualTo(200);
        JsonNode sale = list(get(URL)).get(0);
        assertThat(sale.get("total").asInt()).isEqualTo(5000);
        assertThat(sale.get("items").get(0).get("unit_price").asInt()).isEqualTo(2500);
        assertThat(sale.get("items").get(0).get("subtotal").asInt()).isEqualTo(5000);
    }

    @Test
    void rangoSinVentas() throws Exception {
        seedSales();
        assertThat(body(get(URL, Map.of("from", "2026-12-08", "to", "2026-12-08")))).isEqualTo("[]");
    }

    static Stream<Map<String, String>> porDefecto() {
        return Stream.of(Map.of("from", "2026-12-01"), Map.of("to", "2026-12-09"), Map.of("from", "", "to", ""));
    }

    @ParameterizedTest
    @MethodSource("porDefecto")
    void fechasPorDefecto(Map<String, String> params) throws Exception {
        seedSales();
        assertThat(list(get(URL, params)).size()).isEqualTo(9);
    }

    @Test
    void soloToAnteriorAHoy422() throws Exception {
        MvcResult r = get(URL, Map.of("to", "2026-12-08"));
        assertThat(r.getResponse().getStatus()).isEqualTo(422);
        assertThat(body(r)).isEqualTo(
                "{\"detail\":\"Datos inválidos: la fecha inicial no puede ser posterior a la final\"}");
    }

    static Stream<Arguments> invalidas() {
        return Stream.of(
                Arguments.of(Map.of("from", "2026-13-01"), "fecha inicial"),
                Arguments.of(Map.of("from", "2026-02-30"), "fecha inicial"),
                Arguments.of(Map.of("from", "hoy"), "fecha inicial"),
                Arguments.of(Map.of("to", "09/12/2026"), "fecha final"));
    }

    @ParameterizedTest
    @MethodSource("invalidas")
    void fechasInvalidas422(Map<String, String> params, String label) throws Exception {
        MvcResult r = get(URL, params);
        assertThat(r.getResponse().getStatus()).isEqualTo(422);
        assertThat(body(r)).isEqualTo("{\"detail\":\"Datos inválidos: " + label + " debe tener el formato AAAA-MM-DD\"}");
    }

    @Test
    void rangoDeUnDiaIncluye1930() throws Exception {
        SaleFixtures.addSale(jdbc, ZonedDateTime.of(2026, 12, 9, 19, 30, 0, 0, Dates.BOGOTA), 2, 1, 1800, "efectivo");
        JsonNode same = list(get(URL, Map.of("from", "2026-12-09", "to", "2026-12-09")));
        assertThat(same.size()).isEqualTo(1);
        assertThat(same.get(0).get("created_at").stringValue()).isEqualTo("2026-12-09T19:30:00-05:00");
        assertThat(body(get(URL, Map.of("from", "2026-12-10", "to", "2026-12-10")))).isEqualTo("[]");
    }

    @Test
    void nombreTrasDesactivar() throws Exception {
        assertThat(post(URL, SaleFixtures.venta(5, 1)).getResponse().getStatus()).isEqualTo(201);
        assertThat(delete("/api/products/5").getResponse().getStatus()).isEqualTo(204);
        JsonNode line = list(get(URL)).get(0).get("items").get(0);
        assertThat(line.get("product_name").stringValue()).isEqualTo("Galletas");
        assertThat(line.get("unit_price").asInt()).isEqualTo(1200);
    }
}
