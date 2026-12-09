package com.posjarvis.backend.notification;

import static org.assertj.core.api.Assertions.assertThat;

import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import com.posjarvis.backend.config.AppProperties;
import com.posjarvis.backend.sale.SaleRecords.LowStockItem;
import com.posjarvis.backend.support.FakeNotifierServer;
import java.net.ServerSocket;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import tools.jackson.databind.json.JsonMapper;

class NotifierTest {

    private static final String SECRET = "secreto-de-prueba";
    private static final Map<String, Object> LOW =
            Notifier.lowStockData(List.of(new LowStockItem(3, "Papas 45 g", 5, 8)));
    private static final JsonMapper JSON = JsonMapper.builder().build();

    private FakeNotifierServer server;
    private ListAppender<ILoggingEvent> logs;
    private Logger logger;

    @BeforeEach
    void setUp() throws Exception {
        server = new FakeNotifierServer();
        logger = (Logger) LoggerFactory.getLogger(Notifier.class);
        logs = new ListAppender<>();
        logs.start();
        logger.addAppender(logs);
    }

    @AfterEach
    void tearDown() {
        logger.detachAppender(logs);
        server.close();
    }

    private Notifier notifier(String url, String secret) {
        return new Notifier(new AppProperties("x", "k", url, secret, ""), JSON);
    }

    private String logText() {
        return logs.list.stream().map(ILoggingEvent::getFormattedMessage).reduce("", (a, b) -> a + "\n" + b);
    }

    @Test
    void enviaConSecretoYJsonExacto() {
        notifier(server.url(), SECRET).send("low_stock", LOW);
        assertThat(server.received()).hasSize(1);
        FakeNotifierServer.Received r = server.received().get(0);
        assertThat(r.body()).isEqualTo("{\"type\":\"low_stock\",\"data\":{\"products\":"
                + "[{\"name\":\"Papas 45 g\",\"stock\":5,\"min_stock\":8}]}}");
        assertThat(r.headers().get("X-webhook-secret")).containsExactly(SECRET);
        assertThat(r.headers().get("Content-type")).containsExactly("application/json");
    }

    @Test
    void sinUrlONoSecretoNoLlama() {
        notifier("", SECRET).send("low_stock", LOW);
        notifier(server.url(), "").send("low_stock", LOW);
        notifier(null, null).send("low_stock", LOW);
        assertThat(server.received()).isEmpty();
        assertThat(logText()).contains("low_stock");
        assertThat(logText()).doesNotContain(SECRET);
    }

    @Test
    void servidorCaidoNoLanza() throws Exception {
        int port;
        try (ServerSocket s = new ServerSocket(0)) {
            port = s.getLocalPort();
        }
        notifier("http://127.0.0.1:" + port + "/", SECRET).send("low_stock", LOW);
        assertThat(logText()).contains("No se pudo avisar al notificador (low_stock)");
        assertThat(logText()).doesNotContain(SECRET);
    }

    @Test
    void respuesta502SeRegistra() {
        server.setStatus(502);
        notifier(server.url(), SECRET).send("low_stock", LOW);
        assertThat(logText()).contains("502").contains("low_stock").doesNotContain(SECRET);
    }

    @Test
    void demoraDe6SegundosNoLanzaYVuelveA5() {
        server.setDelay(Duration.ofSeconds(6));
        long start = System.nanoTime();
        notifier(server.url(), SECRET).send("low_stock", LOW);
        Duration took = Duration.ofNanos(System.nanoTime() - start);
        assertThat(took).isLessThan(Duration.ofMillis(6500));
        assertThat(logText()).contains("No se pudo avisar").contains("Timeout").doesNotContain(SECRET);
    }

    @Test
    void sendAsyncNoEspera() throws Exception {
        server.setDelay(Duration.ofSeconds(1));
        Notifier n = notifier(server.url(), SECRET);
        long start = System.nanoTime();
        n.sendAsync("low_stock", LOW);
        assertThat(Duration.ofNanos(System.nanoTime() - start)).isLessThan(Duration.ofMillis(500));
        assertThat(server.awaitCount(1, Duration.ofSeconds(3))).isTrue();
        n.shutdown();
    }
}
