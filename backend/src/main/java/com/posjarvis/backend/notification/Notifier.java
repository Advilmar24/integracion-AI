package com.posjarvis.backend.notification;

import com.posjarvis.backend.config.AppProperties;
import com.posjarvis.backend.sale.SaleRecords.LowStockItem;
import com.posjarvis.backend.sale.SaleRecords.SaleResult;
import com.posjarvis.backend.sale.SaleRecords.SoldLine;
import com.posjarvis.backend.time.Dates;
import jakarta.annotation.PreDestroy;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

/** Avisa al Worker (005). Nunca lanza ni revierte una venta; el secreto nunca se registra. */
@Component
public class Notifier {

    private static final Logger log = LoggerFactory.getLogger(Notifier.class);
    private static final Duration TIMEOUT = Duration.ofSeconds(5);

    private final AppProperties props;
    private final JsonMapper mapper;
    private final HttpClient client = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(TIMEOUT)
            .build();
    private final ExecutorService executor = Executors.newSingleThreadExecutor(r -> {
        Thread t = new Thread(r, "notifier");
        t.setDaemon(true);
        return t;
    });

    public Notifier(AppProperties props, JsonMapper mapper) {
        this.props = props;
        this.mapper = mapper;
    }

    @PreDestroy
    void shutdown() {
        executor.shutdownNow();
    }

    /** Síncrono; nunca lanza. */
    public void send(String type, Object data) {
        try {
            if (AppProperties.isBlank(props.notifierUrl()) || AppProperties.isBlank(props.webhookSecret())) {
                log.warn("Notificación sin enviar (falta NOTIFIER_URL o WEBHOOK_SECRET): {}", type);
                return;
            }
            Map<String, Object> envelope = new LinkedHashMap<>();
            envelope.put("type", type);
            envelope.put("data", data);
            String json = mapper.writeValueAsString(envelope);
            HttpRequest request = HttpRequest.newBuilder(URI.create(props.notifierUrl().strip()))
                    .timeout(TIMEOUT)
                    .header("Content-Type", "application/json")
                    .header("X-Webhook-Secret", props.webhookSecret())
                    .POST(HttpRequest.BodyPublishers.ofString(json, StandardCharsets.UTF_8))
                    .build();
            HttpResponse<Void> response = client.send(request, HttpResponse.BodyHandlers.discarding());
            if (response.statusCode() != 202) {
                log.warn("El notificador respondió {} para {}", response.statusCode(), type);
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            log.warn("No se pudo avisar al notificador ({}): {}", type, e.getClass().getSimpleName());
        } catch (Exception e) {
            log.warn("No se pudo avisar al notificador ({}): {}", type, e.getClass().getSimpleName());
        }
    }

    public void sendAsync(String type, Object data) {
        try {
            executor.submit(() -> send(type, data));
        } catch (Exception e) {
            log.warn("No se pudo avisar al notificador ({}): {}", type, e.getClass().getSimpleName());
        }
    }

    public void saleConfirmed(SaleResult r) {
        try {
            Map<String, Object> sale = saleData(r);
            Map<String, Object> low = r.lowStock().isEmpty() ? null : lowStockData(r.lowStock());
            executor.submit(() -> {
                send("sale", sale);
                if (low != null) {
                    send("low_stock", low);
                }
            });
        } catch (Exception e) {
            log.warn("No se pudo avisar al notificador (sale): {}", e.getClass().getSimpleName());
        }
    }

    static Map<String, Object> saleData(SaleResult r) {
        List<Map<String, Object>> items = new ArrayList<>();
        for (SoldLine l : r.lines()) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("name", l.name());
            m.put("quantity", l.quantity());
            m.put("unit_price", l.unitPrice());
            m.put("subtotal", l.subtotal());
            items.add(m);
        }
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("sale_id", r.saleId());
        data.put("created_at", Dates.toBogotaIso(r.createdAt()));
        data.put("payment_method", r.paymentMethod());
        data.put("total", r.total());
        data.put("items", items);
        return data;
    }

    static Map<String, Object> lowStockData(List<LowStockItem> low) {
        List<Map<String, Object>> products = new ArrayList<>();
        for (LowStockItem p : low) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("name", p.name());
            m.put("stock", p.stock());
            m.put("min_stock", p.min_stock());
            products.add(m);
        }
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("products", products);
        return data;
    }
}
