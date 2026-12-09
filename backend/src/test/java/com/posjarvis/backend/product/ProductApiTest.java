package com.posjarvis.backend.product;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

class ProductApiTest extends ApiTestBase {

    private static final JsonMapper JSON = JsonMapper.builder().build();
    private static final String JUGO =
            "{\"name\":\"Jugo 300 ml\",\"category\":\"Bebidas\",\"price\":2000,\"stock\":20,\"min_stock\":5}";
    private static final String GASEOSA =
            "{\"name\":\"Gaseosa 400 ml\",\"category\":\"Bebidas\",\"price\":2500,\"stock\":24,\"min_stock\":10}";
    private static final String AGUA =
            "{\"name\":\"Agua 600 ml\",\"category\":\"Bebidas\",\"price\":1800,\"stock\":30,\"min_stock\":10}";
    private static final String PAPAS =
            "{\"name\":\"Papas 45 g\",\"category\":\"Snacks\",\"price\":2200,\"stock\":6,\"min_stock\":8}";
    private static final List<String> ALL =
            List.of("Gaseosa 400 ml", "Agua 600 ml", "Papas 45 g", "Chocolatina", "Galletas", "Café 250 g");

    private JsonNode json(MvcResult r) throws Exception {
        return JSON.readTree(body(r));
    }

    private int status(MvcResult r) {
        return r.getResponse().getStatus();
    }

    private List<String> names(MvcResult r) throws Exception {
        assertThat(status(r)).isEqualTo(200);
        return json(r).valueStream().map(n -> n.get("name").stringValue()).toList();
    }

    private long count() {
        return jdbc.queryForObject("SELECT count(*) FROM products", Long.class);
    }

    private void deactivate(int id) {
        jdbc.update("UPDATE products SET active = false WHERE id = ?", id);
    }

    private void assertDetail(MvcResult r, int status, String detail) throws Exception {
        assertThat(status(r)).isEqualTo(status);
        assertThat(body(r)).isEqualTo("{\"detail\":\"" + detail + "\"}");
    }

    private static String with(String base, String field, String valueJson) {
        return base.replaceFirst("\"" + field + "\":(\"[^\"]*\"|[0-9]+)", "\"" + field + "\":" + valueJson);
    }

    private static String without(String base, String field) {
        return base.replaceFirst(",?\"" + field + "\":(\"[^\"]*\"|[0-9]+)", "");
    }

    // ---------- crear ----------

    @Test
    void crearEjemploApi() throws Exception {
        MvcResult r = post("/api/products", JUGO);
        assertThat(status(r)).isEqualTo(201);
        assertThat(body(r)).isEqualTo("{\"id\":7,\"name\":\"Jugo 300 ml\",\"category\":\"Bebidas\",\"price\":2000,"
                + "\"stock\":20,\"min_stock\":5,\"active\":true}");
        assertThat(names(get("/api/products"))).contains("Jugo 300 ml");
    }

    @Test
    void crearSinMinStockUsa5() throws Exception {
        MvcResult r = post("/api/products", without(JUGO, "min_stock"));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("min_stock").asInt()).isEqualTo(5);
    }

    @Test
    void crearRecortaEspacios() throws Exception {
        MvcResult r = post("/api/products", with(with(JUGO, "name", "\"  Jugo 300 ml  \""), "category", "\" Bebidas \""));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("name").stringValue()).isEqualTo("Jugo 300 ml");
        assertThat(json(r).get("category").stringValue()).isEqualTo("Bebidas");
    }

    @Test
    void crearIgnoraIdYActive() throws Exception {
        MvcResult r = post("/api/products", JUGO.replace("{", "{\"id\":99,\"active\":false,"));
        assertThat(status(r)).isEqualTo(201);
        assertThat(json(r).get("id").asInt()).isEqualTo(7);
        assertThat(json(r).get("active").asBoolean()).isTrue();
    }

    @Test
    void crearStockCeroValido() throws Exception {
        assertThat(status(post("/api/products", with(JUGO, "stock", "0")))).isEqualTo(201);
    }

    @ParameterizedTest
    @ValueSource(strings = {"Gaseosa 400 ml", "gaseosa 400 ML", "Gaseósa  400 ml"})
    void nombreRepetido409(String name) throws Exception {
        MvcResult r = post("/api/products", with(JUGO, "name", "\"" + name + "\""));
        assertDetail(r, 409, "Ya existe un producto con el nombre «Gaseosa 400 ml»");
        assertThat(count()).isEqualTo(6);
    }

    @Test
    void nombreDeInactivo409() throws Exception {
        deactivate(5);
        MvcResult r = post("/api/products", with(JUGO, "name", "\"Galletas\""));
        assertDetail(r, 409, "Ya existe un producto inactivo con el nombre «Galletas»");
        assertThat(count()).isEqualTo(6);
    }

    static Stream<Arguments> invalidCreate() {
        return Stream.of(
                Arguments.of("price", "0", "Datos inválidos: precio debe ser mayor que 0"),
                Arguments.of("stock", "-1", "Datos inválidos: stock debe ser mayor o igual que 0"),
                Arguments.of("min_stock", "-1", "Datos inválidos: stock mínimo debe ser mayor o igual que 0"),
                Arguments.of("name", "\"   \"", "Datos inválidos: nombre no puede estar vacío"),
                Arguments.of("name", "\"" + "a".repeat(81) + "\"",
                        "Datos inválidos: nombre admite máximo 80 caracteres"),
                Arguments.of("category", "\"\"", "Datos inválidos: categoría no puede estar vacío"),
                Arguments.of("category", "\"" + "b".repeat(41) + "\"",
                        "Datos inválidos: categoría admite máximo 40 caracteres"),
                Arguments.of("price", "\"dos mil\"", "Datos inválidos: precio debe ser un número entero"),
                Arguments.of("price", "2500.5", "Datos inválidos: precio debe ser un número entero"),
                Arguments.of("price", "true", "Datos inválidos: precio debe ser un número entero"),
                Arguments.of("price", "1000.0", "Datos inválidos: precio debe ser un número entero"),
                Arguments.of("price", "\"5\"", "Datos inválidos: precio debe ser un número entero"),
                Arguments.of("name", "123", "Datos inválidos: nombre debe ser un texto"),
                Arguments.of("name", "null", "Datos inválidos: nombre debe ser un texto"),
                Arguments.of("price", "3000000000", "Datos inválidos: precio debe ser menor o igual que 2147483647"));
    }

    @ParameterizedTest
    @MethodSource("invalidCreate")
    void crearInvalido422(String field, String value, String detail) throws Exception {
        MvcResult r = post("/api/products", JUGO.replaceFirst("\"" + field + "\":(\"[^\"]*\"|[0-9]+)",
                "\"" + field + "\":" + value.replace("$", "\\$")));
        assertDetail(r, 422, detail);
        assertThat(count()).isEqualTo(6);
    }

    @Test
    void nombreAusenteEsObligatorio() throws Exception {
        assertDetail(post("/api/products", without(JUGO, "name").replace("{,", "{")), 422,
                "Datos inválidos: nombre es obligatorio");
    }

    @Test
    void cuerpoNoValido() throws Exception {
        assertDetail(post("/api/products", "[]"), 422, "Datos inválidos: el cuerpo debe ser un objeto JSON");
        assertDetail(post("/api/products", "null"), 422, "Datos inválidos: el cuerpo debe ser un objeto JSON");
        assertDetail(post("/api/products", ""), 422, "Datos inválidos: el cuerpo debe ser un objeto JSON");
        assertDetail(post("/api/products", "{\"name\": "), 422, "Datos inválidos: el cuerpo no es un JSON válido");
        assertDetail(post("/api/products", "{} x"), 422, "Datos inválidos: el cuerpo no es un JSON válido");
    }

    @Test
    void cuerpoSinCabeceraONoJson() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.post("/api/products").header("X-API-Key", API_KEY))
                .andReturn();
        assertDetail(r, 422, "Datos inválidos: el cuerpo debe ser un objeto JSON");
        r = mvc.perform(MockMvcRequestBuilders.post("/api/products").header("X-API-Key", API_KEY)
                .contentType(MediaType.TEXT_PLAIN).content(JUGO.getBytes(StandardCharsets.UTF_8))).andReturn();
        assertThat(status(r)).isEqualTo(201);
    }

    // ---------- editar ----------

    @Test
    void editarPrecio() throws Exception {
        MvcResult r = put("/api/products/1", with(GASEOSA, "price", "2300"));
        assertThat(status(r)).isEqualTo(200);
        assertThat(json(r).get("price").asInt()).isEqualTo(2300);
        assertThat(json(get("/api/products")).get(0).get("price").asInt()).isEqualTo(2300);
    }

    @Test
    void editarConservaPropioNombre() throws Exception {
        MvcResult r = put("/api/products/1", with(GASEOSA, "name", "\"GASEOSA 400 ML\""));
        assertThat(status(r)).isEqualTo(200);
        assertThat(json(r).get("name").stringValue()).isEqualTo("GASEOSA 400 ML");
    }

    @Test
    void editarConNombreDeOtro409() throws Exception {
        MvcResult r = put("/api/products/1", with(GASEOSA, "name", "\"agua 600 ml\""));
        assertDetail(r, 409, "Ya existe un producto con el nombre «Agua 600 ml»");
        assertThat(jdbc.queryForObject("SELECT name FROM products WHERE id = 1", String.class))
                .isEqualTo("Gaseosa 400 ml");
    }

    @Test
    void editarInvalido422() throws Exception {
        assertDetail(put("/api/products/1", with(GASEOSA, "price", "0")), 422,
                "Datos inválidos: precio debe ser mayor que 0");
        assertDetail(put("/api/products/1", with(GASEOSA, "stock", "-1")), 422,
                "Datos inválidos: stock debe ser mayor o igual que 0");
        assertDetail(put("/api/products/1", without(GASEOSA, "min_stock")), 422,
                "Datos inválidos: stock mínimo es obligatorio");
        Map<String, Object> row = jdbc.queryForMap("SELECT price, stock, min_stock FROM products WHERE id = 1");
        assertThat(row).containsEntry("price", 2500).containsEntry("stock", 24).containsEntry("min_stock", 10);
    }

    @Test
    void editarInexistenteOInactivo404() throws Exception {
        assertDetail(put("/api/products/999", GASEOSA), 404, "Producto no encontrado");
        deactivate(5);
        MvcResult r = put("/api/products/5", "{\"name\":\"Galletas\",\"category\":\"Snacks\",\"price\":9999,"
                + "\"stock\":5,\"min_stock\":10}");
        assertThat(status(r)).isEqualTo(404);
        assertThat(jdbc.queryForObject("SELECT price FROM products WHERE id = 5", Integer.class)).isEqualTo(1200);
    }

    @Test
    void editarNoCambiaActive() throws Exception {
        MvcResult r = put("/api/products/1", GASEOSA.replace("{", "{\"active\":false,"));
        assertThat(status(r)).isEqualTo(200);
        assertThat(json(r).get("active").asBoolean()).isTrue();
    }

    @Test
    void idNoEntero422() throws Exception {
        String expected = "Datos inválidos: id debe ser un número entero";
        assertDetail(put("/api/products/abc", GASEOSA), 422, expected);
        assertDetail(delete("/api/products/abc"), 422, expected);
        assertDetail(put("/api/products/1.5", "{}"), 422, expected);
        assertDetail(put("/api/products/low-stock", AGUA), 422, expected);
        assertDetail(delete("/api/products/low-stock"), 422, expected);
    }

    @Test
    void idFueraDeRango404() throws Exception {
        assertDetail(put("/api/products/99999999999", GASEOSA), 404, "Producto no encontrado");
        assertDetail(delete("/api/products/0"), 404, "Producto no encontrado");
    }

    // ---------- desactivar ----------

    @Test
    void desactivar() throws Exception {
        MvcResult r = delete("/api/products/5");
        assertThat(status(r)).isEqualTo(204);
        assertThat(r.getResponse().getContentAsByteArray()).isEmpty();
        assertThat(names(get("/api/products"))).doesNotContain("Galletas");
        Map<String, Object> row = jdbc.queryForMap(
                "SELECT name, category, price, stock, min_stock, active FROM products WHERE id = 5");
        assertThat(row).containsEntry("name", "Galletas").containsEntry("price", 1200)
                .containsEntry("stock", 5).containsEntry("min_stock", 10).containsEntry("active", false);
    }

    @Test
    void desactivarInexistenteYDosVeces404() throws Exception {
        assertDetail(delete("/api/products/999"), 404, "Producto no encontrado");
        assertThat(status(delete("/api/products/5"))).isEqualTo(204);
        assertThat(status(delete("/api/products/5"))).isEqualTo(404);
    }

    // ---------- listado y búsqueda ----------

    @Test
    void catalogoSeisActivosEnOrden() throws Exception {
        MvcResult r = get("/api/products");
        assertThat(status(r)).isEqualTo(200);
        assertThat(body(r)).startsWith("[{\"id\":1,\"name\":\"Gaseosa 400 ml\",\"category\":\"Bebidas\","
                + "\"price\":2500,\"stock\":24,\"min_stock\":10,\"active\":true},");
        assertThat(json(r).valueStream().map(n -> n.get("id").asInt()).toList()).containsExactly(1, 2, 3, 4, 5, 6);
    }

    static Stream<Arguments> terms() {
        return Stream.of(
                Arguments.of("gase", List.of("Gaseosa 400 ml")),
                Arguments.of("AGUA", List.of("Agua 600 ml")),
                Arguments.of("400", List.of("Gaseosa 400 ml")),
                Arguments.of("ga", List.of("Gaseosa 400 ml", "Galletas")),
                Arguments.of("gas", List.of("Gaseosa 400 ml")),
                Arguments.of("cafe", List.of("Café 250 g")),
                Arguments.of("CAFÉ", List.of("Café 250 g")),
                Arguments.of("café", List.of("Café 250 g")),
                Arguments.of("cafes", List.of("Café 250 g")),
                Arguments.of("galleta", List.of("Galletas")),
                Arguments.of("galletas", List.of("Galletas")),
                Arguments.of("gaseosas", List.of("Gaseosa 400 ml")),
                Arguments.of("xyz", List.of()),
                Arguments.of("%", List.of()),
                Arguments.of("_", List.of()),
                Arguments.of("'", List.of()),
                Arguments.of("\"", List.of()));
    }

    @ParameterizedTest
    @MethodSource("terms")
    void busqueda(String term, List<String> expected) throws Exception {
        assertThat(names(get("/api/products", Map.of("name", term)))).isEqualTo(expected);
    }

    @ParameterizedTest
    @ValueSource(strings = {"", "   "})
    void filtroVacioDevuelveTodo(String term) throws Exception {
        assertThat(names(get("/api/products", Map.of("name", term)))).isEqualTo(ALL);
    }

    @Test
    void inactivoNoApareceEnListadoNiBusqueda() throws Exception {
        deactivate(5);
        assertThat(names(get("/api/products"))).doesNotContain("Galletas");
        assertThat(names(get("/api/products", Map.of("name", "galle")))).isEmpty();
    }

    // ---------- low-stock ----------

    private List<String> low() throws Exception {
        return names(get("/api/products/low-stock"));
    }

    @Test
    void lowStockDatosDePrueba() throws Exception {
        MvcResult r = get("/api/products/low-stock");
        assertThat(body(r)).isEqualTo("[{\"id\":3,\"name\":\"Papas 45 g\",\"category\":\"Snacks\",\"price\":2200,"
                + "\"stock\":6,\"min_stock\":8,\"active\":true},{\"id\":5,\"name\":\"Galletas\","
                + "\"category\":\"Snacks\",\"price\":1200,\"stock\":5,\"min_stock\":10,\"active\":true}]");
    }

    @Test
    void stockIgualAlMinimoCuenta() throws Exception {
        assertThat(status(put("/api/products/2", with(with(AGUA, "stock", "10"), "min_stock", "10")))).isEqualTo(200);
        assertThat(low()).containsExactly("Agua 600 ml", "Papas 45 g", "Galletas");
    }

    @Test
    void stockCeroCuenta() throws Exception {
        assertThat(status(post("/api/products", with(with(JUGO, "stock", "0"), "min_stock", "0")))).isEqualTo(201);
        assertThat(low()).contains("Jugo 300 ml");
    }

    @Test
    void reponerSacaDeLaLista() throws Exception {
        assertThat(status(put("/api/products/3", with(PAPAS, "stock", "9")))).isEqualTo(200);
        assertThat(low()).containsExactly("Galletas");
    }

    @Test
    void inactivoNoCuentaEnLowStock() throws Exception {
        deactivate(5);
        assertThat(low()).containsExactly("Papas 45 g");
    }
}
