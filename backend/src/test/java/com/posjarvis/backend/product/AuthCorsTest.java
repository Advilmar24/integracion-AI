package com.posjarvis.backend.product;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

class AuthCorsTest extends ApiTestBase {

    static final String DETAIL = "{\"detail\":\"Falta la clave o es incorrecta\"}";
    static final String JUGO = "{\"name\":\"Jugo\",\"category\":\"Bebidas\",\"price\":0,\"stock\":1}";

    private List<MockHttpServletRequestBuilder> routes() {
        return List.of(
                MockMvcRequestBuilders.get("/api/products"),
                MockMvcRequestBuilders.get("/api/products/low-stock"),
                MockMvcRequestBuilders.post("/api/products").contentType(MediaType.APPLICATION_JSON).content(JUGO),
                MockMvcRequestBuilders.put("/api/products/1").contentType(MediaType.APPLICATION_JSON).content("{}"),
                MockMvcRequestBuilders.delete("/api/products/1"));
    }

    @Test
    void sinClaveIncorrectaONoAscii401() throws Exception {
        for (String key : new String[] {null, "otra", "CLAVE-DE-PRUEBA", "clave de-prueba", "cláve", ""}) {
            for (MockHttpServletRequestBuilder route : routes()) {
                if (key != null) {
                    route.header("X-API-Key", key);
                }
                MvcResult r = mvc.perform(route).andReturn();
                assertThat(r.getResponse().getStatus()).as("clave=" + key).isEqualTo(401);
                assertThat(body(r)).isEqualTo(DETAIL);
            }
        }
        assertThat(jdbc.queryForObject("SELECT count(*) FROM products WHERE active", Long.class)).isEqualTo(6);
    }

    @Test
    void claveGanaAlCuerpoInvalido() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.post("/api/products").contentType(MediaType.APPLICATION_JSON).content("{x"))
                .andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(401);
        r = mvc.perform(MockMvcRequestBuilders.put("/api/products/abc").contentType(MediaType.APPLICATION_JSON).content("{}")).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(401);
    }

    @Test
    void nombreDeCabeceraSinDistinguirMayusculas() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.get("/api/products").header("x-api-key", API_KEY)).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(200);
    }

    @Test
    void preflightSinClaveConOrigenPermitido() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.options("/api/products")
                .header("Origin", "http://localhost:5173")
                .header("Access-Control-Request-Method", "GET")
                .header("Access-Control-Request-Headers", "x-api-key")).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(200);
        assertThat(r.getResponse().getHeader("Access-Control-Allow-Origin")).isEqualTo("http://localhost:5173");
    }

    @Test
    void respuesta401LlevaCabeceraCors() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.get("/api/products").header("Origin", "http://localhost:5173")).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(401);
        assertThat(r.getResponse().getHeader("Access-Control-Allow-Origin")).isEqualTo("http://localhost:5173");
    }

    @Test
    void origenNoPermitidoSinCabeceraCors() throws Exception {
        MvcResult r = mvc.perform(MockMvcRequestBuilders.options("/api/products")
                .header("Origin", "http://evil.test")
                .header("Access-Control-Request-Method", "GET")).andReturn();
        assertThat(r.getResponse().getHeader("Access-Control-Allow-Origin")).isNull();
    }
}
