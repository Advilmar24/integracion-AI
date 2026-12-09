package com.posjarvis.backend.sale;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.sale.SaleRecords.SaleResult;
import com.posjarvis.backend.support.ApiTestBase;
import com.posjarvis.backend.web.ApiException;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.node.ObjectNode;

class SaleConcurrencyTest extends ApiTestBase {

    @Autowired
    private SaleService saleService;

    private SaleInput galletas3() {
        ObjectNode o = (ObjectNode) JsonMapper.builder().build().readTree(
                "{\"payment_method\":\"efectivo\",\"items\":[{\"product_id\":5,\"quantity\":3}]}");
        return SaleInput.from(o);
    }

    @Test
    void dosVentasSimultaneasDelUltimoStock() throws Exception {
        for (int round = 0; round < 5; round++) {
            jdbc.execute("TRUNCATE sale_items, sales RESTART IDENTITY CASCADE");
            jdbc.update("UPDATE products SET stock = 5 WHERE id = 5");
            CountDownLatch ready = new CountDownLatch(2);
            CountDownLatch go = new CountDownLatch(1);
            List<Object> outcomes = new CopyOnWriteArrayList<>();
            Runnable task = () -> {
                ready.countDown();
                try {
                    go.await();
                    outcomes.add(saleService.create(galletas3()));
                } catch (Exception e) {
                    outcomes.add(e);
                }
            };
            Thread a = new Thread(task);
            Thread b = new Thread(task);
            a.start();
            b.start();
            ready.await();
            go.countDown();
            a.join(15000);
            b.join(15000);
            assertThat(outcomes).hasSize(2);
            assertThat(outcomes.stream().filter(o -> o instanceof SaleResult)).hasSize(1);
            List<Object> failures = outcomes.stream().filter(o -> o instanceof ApiException).toList();
            assertThat(failures).hasSize(1);
            ApiException ex = (ApiException) failures.get(0);
            assertThat(ex.status()).isEqualTo(409);
            assertThat(ex.getMessage()).isEqualTo("Stock insuficiente: Galletas (disponible 2)");
            assertThat(jdbc.queryForObject("SELECT stock FROM products WHERE id = 5", Integer.class)).isEqualTo(2);
            assertThat(jdbc.queryForObject("SELECT count(*) FROM sales", Long.class)).isEqualTo(1L);
        }
    }
}
