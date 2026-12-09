package com.posjarvis.backend.notification;

import static com.posjarvis.backend.support.SaleFixtures.DEMO;
import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import com.posjarvis.backend.support.FakeNotifierServer;
import com.posjarvis.backend.time.Dates;
import java.io.IOException;
import java.time.Duration;
import java.time.ZonedDateTime;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MvcResult;

class DailySummaryTest extends ApiTestBase {

    private static final String URL = "/api/notifications/daily-summary";
    private static final String ACCEPTED = "{\"detail\":\"Resumen aceptado para envío\"}";
    private static final String BAJOS = "[{\"name\":\"Papas 45 g\",\"stock\":6,\"min_stock\":8},"
            + "{\"name\":\"Galletas\",\"stock\":5,\"min_stock\":10}]";
    static final FakeNotifierServer server;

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
        r.add("app.webhook-secret", () -> "secreto-de-prueba");
    }

    @AfterAll
    static void stop() {
        server.close();
    }

    @BeforeEach
    void clear() {
        server.received().clear();
    }

    private String lastEvent(int expected) throws Exception {
        assertThat(server.awaitCount(expected, Duration.ofSeconds(8))).isTrue();
        return server.received().get(server.received().size() - 1).body();
    }

    private MvcResult trigger() throws Exception {
        return post(URL, "");
    }

    @Test
    void resumenSeed202() throws Exception {
        seedSales();
        MvcResult r = trigger();
        assertThat(r.getResponse().getStatus()).isEqualTo(202);
        assertThat(body(r)).isEqualTo(ACCEPTED);
        assertThat(lastEvent(1)).isEqualTo("{\"type\":\"daily_summary\",\"data\":{\"date\":\"2026-12-09\","
                + "\"total\":86400,\"sales_count\":9,\"low_stock\":" + BAJOS + "}}");
    }

    @Test
    void resumenTrasDemo() throws Exception {
        seedSales();
        assertThat(post("/api/sales", DEMO).getResponse().getStatus()).isEqualTo(201);
        assertThat(server.awaitCount(2, Duration.ofSeconds(8))).isTrue();
        assertThat(trigger().getResponse().getStatus()).isEqualTo(202);
        assertThat(lastEvent(3)).isEqualTo("{\"type\":\"daily_summary\",\"data\":{\"date\":\"2026-12-09\","
                + "\"total\":98100,\"sales_count\":10,\"low_stock\":[{\"name\":\"Papas 45 g\",\"stock\":5,"
                + "\"min_stock\":8},{\"name\":\"Galletas\",\"stock\":5,\"min_stock\":10}]}}");
    }

    @Test
    void resumenSinVentas() throws Exception {
        assertThat(trigger().getResponse().getStatus()).isEqualTo(202);
        assertThat(lastEvent(1)).isEqualTo("{\"type\":\"daily_summary\",\"data\":{\"date\":\"2026-12-09\","
                + "\"total\":0,\"sales_count\":0,\"low_stock\":" + BAJOS + "}}");
    }

    @Test
    void resumenDespuesDeMedianoche() throws Exception {
        seedSales();
        clock.set(ZonedDateTime.of(2026, 12, 10, 0, 5, 0, 0, Dates.BOGOTA));
        assertThat(trigger().getResponse().getStatus()).isEqualTo(202);
        assertThat(lastEvent(1)).startsWith("{\"type\":\"daily_summary\",\"data\":{\"date\":\"2026-12-10\","
                + "\"total\":0,\"sales_count\":0");
    }

    @Test
    void sinClave401YNadaSeEnvia() throws Exception {
        var r = mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post(URL)).andReturn();
        assertThat(r.getResponse().getStatus()).isEqualTo(401);
        Thread.sleep(500);
        assertThat(server.received()).isEmpty();
    }
}
