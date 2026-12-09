package com.posjarvis.backend.sale;

import static com.posjarvis.backend.support.SaleFixtures.DEMO;
import static com.posjarvis.backend.support.SaleFixtures.venta;
import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

class SaleApiTest extends ApiTestBase {

    private static final JsonMapper JSON = JsonMapper.builder().build();
    private static final String GALLETAS_5 = "Stock insuficiente: Galletas (disponible 5)";

    private JsonNode json(MvcResult r) throws Exception {
        return JSON.readTree(body(r));
    }

    private int status(MvcResult r) {
        return r.getResponse().getStatus();
    }

    private int stock(int id) {
        return jdbc.queryForObject("SELECT stock FROM products WHERE id = ?", Integer.class, id);
    }

    private record Snap(long sales, long items, List<Integer> stocks) {
    }

    private Snap snapshot() {
        return new Snap(jdbc.queryForObject("SELECT count(*) FROM sales", Long.class),
                jdbc.queryForObject("SELECT count(*) FROM sale_items", Long.class),
                jdbc.queryForList("SELECT stock FROM products ORDER BY id", Integer.class));
    }

    private void assertDetail(MvcResult r, int status, String detail) throws Exception {
        assertThat(status(r)).isEqualTo(status);
        assertThat(body(r)).isEqualTo("{\"detail\":\"" + detail + "\"}");
    }

    @Test
    void vender2Gaseosas_p04() throws Exception {
        MvcResult r = post("/api/sales", venta(1, 2));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("total").asLong()).isEqualTo(5000);
        assertThat(json(r).get("low_stock").size()).isZero();
        assertThat(stock(1)).isEqualTo(22);
    }

    @Test
    void ventaDemostracion_p08() throws Exception {
        seedSales();
        MvcResult r = post("/api/sales", DEMO);
        assertThat(status(r)).isEqualTo(201);
        assertThat(body(r)).isEqualTo("{\"sale_id\":10,\"total\":11700,\"created_at\":\"2026-12-09T09:15:00-05:00\","
                + "\"low_stock\":[{\"id\":3,\"name\":\"Papas 45 g\",\"stock\":5,\"min_stock\":8}]}");
        assertThat(List.of(stock(1), stock(3), stock(4))).containsExactly(22, 5, 37);
        List<Map<String, Object>> lines = jdbc.queryForList(
                "SELECT product_id, quantity, unit_price, subtotal FROM sale_items WHERE sale_id = 10 ORDER BY id");
        assertThat(lines).extracting(m -> m.get("product_id"), m -> m.get("quantity"), m -> m.get("unit_price"),
                m -> m.get("subtotal")).containsExactly(
                org.assertj.core.groups.Tuple.tuple(1, 2, 2500, 5000),
                org.assertj.core.groups.Tuple.tuple(3, 1, 2200, 2200),
                org.assertj.core.groups.Tuple.tuple(4, 3, 1500, 4500));
    }

    @Test
    void ignoraPreciosDelCliente() throws Exception {
        String body = "{\"payment_method\":\"efectivo\",\"total\":1,\"items\":["
                + "{\"product_id\":1,\"quantity\":2,\"unit_price\":1,\"subtotal\":1,\"price\":1},"
                + "{\"product_id\":3,\"quantity\":1,\"unit_price\":1},{\"product_id\":4,\"quantity\":3,\"price\":1}]}";
        MvcResult r = post("/api/sales", body);
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("total").asLong()).isEqualTo(11700);
        assertThat(jdbc.queryForList("SELECT unit_price FROM sale_items ORDER BY id", Integer.class))
                .containsExactly(2500, 2200, 1500);
    }

    @Test
    void sumaCantidadesRepetidas() throws Exception {
        MvcResult r = post("/api/sales", venta(1, 1, 1, 1));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("total").asLong()).isEqualTo(5000);
        assertThat(stock(1)).isEqualTo(22);
        assertThat(jdbc.queryForList("SELECT product_id || ':' || quantity FROM sale_items", String.class))
                .containsExactly("1:2");
    }

    @Test
    void ventaDejaStockEnCero() throws Exception {
        MvcResult r = post("/api/sales", venta(5, 5));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("low_stock").toString())
                .isEqualTo("[{\"id\":5,\"name\":\"Galletas\",\"stock\":0,\"min_stock\":10}]");
    }

    @Test
    void stockIgualAlMinimoCuenta() throws Exception {
        MvcResult r = post("/api/sales", venta(2, 20));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("low_stock").toString())
                .isEqualTo("[{\"id\":2,\"name\":\"Agua 600 ml\",\"stock\":10,\"min_stock\":10}]");
    }

    @Test
    void lowStockSoloDeLaVenta() throws Exception {
        MvcResult r = post("/api/sales", venta(6, 1));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("low_stock").size()).isZero();
    }

    @Test
    void lowStockOrdenadoPorId() throws Exception {
        MvcResult r = post("/api/sales", venta(5, 1, 3, 1));
        assertThat(json(r).get("low_stock").toString()).isEqualTo(
                "[{\"id\":3,\"name\":\"Papas 45 g\",\"stock\":5,\"min_stock\":8},"
                        + "{\"id\":5,\"name\":\"Galletas\",\"stock\":4,\"min_stock\":10}]");
    }

    @Test
    void createdAtEnHoraColombia() throws Exception {
        MvcResult r = post("/api/sales", venta(1, 1));
        assertThat(json(r).get("created_at").stringValue()).isEqualTo("2026-12-09T09:15:00-05:00");
        assertThat(jdbc.queryForObject("SELECT created_at = '2026-12-09T14:15:00Z'::timestamptz FROM sales",
                Boolean.class)).isTrue();
    }

    @Test
    void sinStock409_p05() throws Exception {
        seedSales();
        Snap before = snapshot();
        MvcResult r = post("/api/sales", venta(5, 10));
        assertDetail(r, 409, GALLETAS_5);
        assertThat(snapshot()).isEqualTo(before);
        JsonNode summary = json(get("/api/summary/today"));
        assertThat(summary.get("total").asLong()).isEqualTo(86400);
        assertThat(summary.get("sales_count").asLong()).isEqualTo(9);
    }

    @Test
    void ventaMixta409NoGuardaNada_p06() throws Exception {
        seedSales();
        Snap before = snapshot();
        MvcResult r = post("/api/sales", venta(1, 2, 5, 10));
        assertDetail(r, 409, GALLETAS_5);
        Snap after = snapshot();
        assertThat(after).isEqualTo(before);
        assertThat(stock(1)).isEqualTo(24);
        assertThat(after.sales()).isEqualTo(9);
        assertThat(after.items()).isEqualTo(16);
    }

    @Test
    void repetidosQueSuperanStock409() throws Exception {
        Snap before = snapshot();
        assertDetail(post("/api/sales", venta(5, 3, 5, 3)), 409, GALLETAS_5);
        assertThat(snapshot()).isEqualTo(before);
    }

    @Test
    void variosInsuficientesNombraMenorId() throws Exception {
        assertDetail(post("/api/sales", venta(3, 7, 5, 6)), 409, "Stock insuficiente: Papas 45 g (disponible 6)");
        assertDetail(post("/api/sales", venta(5, 6, 3, 7)), 409, "Stock insuficiente: Papas 45 g (disponible 6)");
    }

    @Test
    void reintentoTras409() throws Exception {
        assertThat(status(post("/api/sales", venta(5, 10)))).isEqualTo(409);
        assertThat(status(post("/api/sales", venta(5, 5)))).isEqualTo(201);
        assertThat(stock(5)).isZero();
    }

    @Test
    void productoInexistente404() throws Exception {
        Snap before = snapshot();
        assertDetail(post("/api/sales", venta(1, 2, 999, 1)), 404, "Producto no encontrado (id 999)");
        assertThat(snapshot()).isEqualTo(before);
    }

    @Test
    void productoInactivo404() throws Exception {
        jdbc.update("UPDATE products SET active = false WHERE id = 5");
        Snap before = snapshot();
        assertDetail(post("/api/sales", venta(5, 1)), 404, "Producto no encontrado (id 5)");
        assertThat(snapshot()).isEqualTo(before);
    }

    @Test
    void inexistenteGanaAInsuficiente() throws Exception {
        assertDetail(post("/api/sales", venta(5, 10, 999, 1)), 404, "Producto no encontrado (id 999)");
    }

    static Stream<Arguments> invalidos() {
        String base = "{\"payment_method\":\"efectivo\",\"items\":[{\"product_id\":1,\"quantity\":1}]}";
        return Stream.of(
                Arguments.of("{\"payment_method\":\"efectivo\",\"items\":[]}", "carrito no puede estar vacío"),
                Arguments.of("{\"payment_method\":\"efectivo\"}", "carrito es obligatorio"),
                Arguments.of("{\"payment_method\":\"efectivo\",\"items\":{\"product_id\":1,\"quantity\":1}}",
                        "carrito debe ser una lista"),
                Arguments.of("{\"payment_method\":\"efectivo\",\"items\":null}", "carrito debe ser una lista"),
                Arguments.of("{\"payment_method\":\"efectivo\",\"items\":[1]}", "carrito tiene un valor inválido"),
                Arguments.of(item("\"product_id\":1,\"quantity\":0"), "cantidad debe ser mayor que 0"),
                Arguments.of(item("\"product_id\":1,\"quantity\":-2"), "cantidad debe ser mayor que 0"),
                Arguments.of(item("\"product_id\":1,\"quantity\":1.5"), "cantidad debe ser un número entero"),
                Arguments.of(item("\"product_id\":1,\"quantity\":\"2\""), "cantidad debe ser un número entero"),
                Arguments.of(item("\"product_id\":1"), "cantidad es obligatorio"),
                Arguments.of(item("\"product_id\":\"1\",\"quantity\":1"), "producto debe ser un número entero"),
                Arguments.of(item("\"product_id\":true,\"quantity\":1"), "producto debe ser un número entero"),
                Arguments.of(item("\"product_id\":0,\"quantity\":1"), "producto debe ser mayor o igual que 1"),
                Arguments.of(item("\"quantity\":1"), "producto es obligatorio"),
                Arguments.of(item("\"product_id\":1,\"quantity\":3000000000"),
                        "cantidad debe ser menor o igual que 2147483647"),
                Arguments.of("{\"payment_method\":\"bitcoin\",\"items\":[{\"product_id\":1,\"quantity\":1}]}",
                        "método de pago debe ser efectivo, tarjeta o transferencia"),
                Arguments.of("{\"payment_method\":\"Efectivo\",\"items\":[{\"product_id\":1,\"quantity\":1}]}",
                        "método de pago debe ser efectivo, tarjeta o transferencia"),
                Arguments.of("{\"payment_method\":null,\"items\":[{\"product_id\":1,\"quantity\":1}]}",
                        "método de pago debe ser efectivo, tarjeta o transferencia"),
                Arguments.of("{\"items\":[{\"product_id\":1,\"quantity\":1}]}", "método de pago es obligatorio"),
                Arguments.of("[]", "el cuerpo debe ser un objeto JSON"),
                Arguments.of("", "el cuerpo debe ser un objeto JSON"),
                Arguments.of("{\"payment_method\": ", "el cuerpo no es un JSON válido"));
    }

    private static String item(String fields) {
        return "{\"payment_method\":\"efectivo\",\"items\":[{" + fields + "}]}";
    }

    @ParameterizedTest
    @MethodSource("invalidos")
    void datosInvalidos422(String body, String detail) throws Exception {
        Snap before = snapshot();
        assertDetail(post("/api/sales", body), 422, "Datos inválidos: " + detail);
        assertThat(snapshot()).isEqualTo(before);
    }

    @Test
    void totalSuperaMaximo422() throws Exception {
        MvcResult put = put("/api/products/6",
                "{\"name\":\"Café 250 g\",\"category\":\"Despensa\",\"price\":9800,\"stock\":1000000,\"min_stock\":4}");
        assertThat(status(put)).isEqualTo(200);
        assertDetail(post("/api/sales", venta(6, 300000)), 422,
                "Datos inválidos: el total de la venta supera el máximo permitido");
        assertThat(stock(6)).isEqualTo(1000000);
        assertThat(snapshot().sales()).isZero();
    }

    @Test
    void sinClave401() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.post("/api/sales").contentType(MediaType.APPLICATION_JSON)
                .content("{}")).andReturn();
        assertDetail(r, 401, "Falta la clave o es incorrecta");
        for (String url : List.of("/api/sales", "/api/summary/today", "/api/reports/top-products?limit=0")) {
            assertThat(status(mvc.perform(MockMvcRequestBuilders.get(url)).andReturn())).isEqualTo(401);
        }
        assertThat(status(mvc.perform(MockMvcRequestBuilders.post("/api/notifications/daily-summary")).andReturn()))
                .isEqualTo(401);
    }

    @Test
    void lineaInexistenteTrasDescontarRevierteTodo() throws Exception {
        Snap before = snapshot();
        assertThat(status(post("/api/sales", venta(1, 2, 3, 1, 999, 1)))).isEqualTo(404);
        assertThat(snapshot()).isEqualTo(before);
    }
}
