package com.posjarvis.backend.web;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.MvcResult;

class HealthTest extends ApiTestBase {

    @Test
    void healthSinClave() throws Exception {
        MvcResult r = mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get("/health"))
                .andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(200);
        assertThat(body(r)).isEqualTo("{\"status\":\"ok\"}");
    }

    @Test
    void rutaInexistente() throws Exception {
        MvcResult r = mvc.perform(
                org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get("/api/no-existe")).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(404);
        assertThat(body(r)).isEqualTo("{\"detail\":\"Not Found\"}");
    }

    @Test
    void metodoNoPermitido() throws Exception {
        MvcResult r = mvc.perform(
                org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch("/health")).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(405);
        assertThat(body(r)).isEqualTo("{\"detail\":\"Method Not Allowed\"}");
    }
}
