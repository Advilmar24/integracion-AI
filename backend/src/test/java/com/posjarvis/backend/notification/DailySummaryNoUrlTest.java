package com.posjarvis.backend.notification;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.MvcResult;

/** Con el perfil de pruebas el notificador no está configurado: el resumen igual responde 202. */
class DailySummaryNoUrlTest extends ApiTestBase {

    @Test
    void sinUrl202() throws Exception {
        MvcResult r = post("/api/notifications/daily-summary", "");
        assertThat(r.getResponse().getStatus()).isEqualTo(202);
        assertThat(body(r)).isEqualTo("{\"detail\":\"Resumen aceptado para envío\"}");
    }
}
