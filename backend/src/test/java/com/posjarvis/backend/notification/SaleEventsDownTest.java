package com.posjarvis.backend.notification;

import static com.posjarvis.backend.support.SaleFixtures.DEMO;
import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import java.net.ServerSocket;
import org.junit.jupiter.api.Test;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** Notificador caído (puerto cerrado) o sin configurar: la venta se guarda igual. */
class SaleEventsDownTest extends ApiTestBase {

    @DynamicPropertySource
    static void props(DynamicPropertyRegistry r) throws Exception {
        int port;
        try (ServerSocket s = new ServerSocket(0)) {
            port = s.getLocalPort();
        }
        String url = "http://127.0.0.1:" + port + "/";
        r.add("app.notifier-url", () -> url);
        r.add("app.webhook-secret", () -> "secreto-de-prueba");
    }

    @Test
    void notificadorCaido201YVentaGuardada() throws Exception {
        seedSales();
        var r = post("/api/sales", DEMO);
        assertThat(r.getResponse().getStatus()).isEqualTo(201);
        assertThat(body(r)).contains("\"total\":11700");
        assertThat(jdbc.queryForObject("SELECT count(*) FROM sales", Long.class)).isEqualTo(10L);
        assertThat(jdbc.queryForObject("SELECT stock FROM products WHERE id = 3", Integer.class)).isEqualTo(5);
        assertThat(body(get("/api/summary/today"))).contains("\"total\":98100").contains("\"sales_count\":10");
    }
}
