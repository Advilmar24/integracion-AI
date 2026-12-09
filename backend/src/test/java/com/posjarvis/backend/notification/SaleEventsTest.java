package com.posjarvis.backend.notification;

import static com.posjarvis.backend.support.SaleFixtures.DEMO;
import static com.posjarvis.backend.support.SaleFixtures.venta;
import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import com.posjarvis.backend.support.FakeNotifierServer;
import java.io.IOException;
import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

class SaleEventsTest extends ApiTestBase {

    static final String SECRET = "secreto-de-prueba";
    static FakeNotifierServer server;

    static {
        try {
            server = new FakeNotifierServer();
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    @DynamicPropertySource
    static void props(DynamicPropertyRegistry r) {
        r.add("app.notifier-url", server::url);
        r.add("app.webhook-secret", () -> SECRET);
    }

    @AfterAll
    static void stop() {
        server.close();
    }

    @BeforeEach
    void clear() {
        server.received().clear();
        server.setStatus(202);
    }

    private static final String SALE_EVENT = "{\"type\":\"sale\",\"data\":{\"sale_id\":10,"
            + "\"created_at\":\"2026-12-09T09:15:00-05:00\",\"payment_method\":\"efectivo\",\"total\":11700,"
            + "\"items\":[{\"name\":\"Gaseosa 400 ml\",\"quantity\":2,\"unit_price\":2500,\"subtotal\":5000},"
            + "{\"name\":\"Papas 45 g\",\"quantity\":1,\"unit_price\":2200,\"subtotal\":2200},"
            + "{\"name\":\"Chocolatina\",\"quantity\":3,\"unit_price\":1500,\"subtotal\":4500}]}}";
    private static final String LOW_EVENT = "{\"type\":\"low_stock\",\"data\":{\"products\":"
            + "[{\"name\":\"Papas 45 g\",\"stock\":5,\"min_stock\":8}]}}";

    private List<String> bodies() {
        return server.received().stream().map(FakeNotifierServer.Received::body).toList();
    }

    @Test
    void demoEnviaSaleYLowStockEnOrden() throws Exception {
        seedSales();
        assertThat(post("/api/sales", DEMO).getResponse().getStatus()).isEqualTo(201);
        assertThat(server.awaitCount(2, Duration.ofSeconds(8))).isTrue();
        assertThat(bodies()).containsExactly(SALE_EVENT, LOW_EVENT);
        assertThat(server.received().get(0).headers().get("X-webhook-secret")).containsExactly(SECRET);
    }

    @Test
    void cafeSoloSale() throws Exception {
        seedSales();
        assertThat(post("/api/sales", venta(6, 1)).getResponse().getStatus()).isEqualTo(201);
        assertThat(server.awaitCount(1, Duration.ofSeconds(8))).isTrue();
        Thread.sleep(500);
        assertThat(bodies()).hasSize(1);
        assertThat(bodies().get(0)).startsWith("{\"type\":\"sale\"");
    }

    @Test
    void errores409y404NoEnvianNada() throws Exception {
        seedSales();
        assertThat(post("/api/sales", venta(5, 6)).getResponse().getStatus()).isEqualTo(409);
        assertThat(post("/api/sales", venta(999, 1)).getResponse().getStatus()).isEqualTo(404);
        assertThat(post("/api/sales", "{}").getResponse().getStatus()).isEqualTo(422);
        Thread.sleep(1000);
        assertThat(server.received()).isEmpty();
    }

    @Test
    void workerCon502NoAfectaLaVenta() throws Exception {
        seedSales();
        server.setStatus(502);
        assertThat(post("/api/sales", DEMO).getResponse().getStatus()).isEqualTo(201);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM sales", Long.class)).isEqualTo(10L);
    }
}
