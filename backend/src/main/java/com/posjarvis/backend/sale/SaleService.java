package com.posjarvis.backend.sale;

import com.posjarvis.backend.notification.Notifier;
import com.posjarvis.backend.sale.SaleRecords.LowStockItem;
import com.posjarvis.backend.sale.SaleRecords.SaleOut;
import com.posjarvis.backend.sale.SaleRecords.SaleResult;
import com.posjarvis.backend.sale.SaleRecords.SoldLine;
import com.posjarvis.backend.time.Dates;
import com.posjarvis.backend.web.ApiException;
import com.posjarvis.backend.web.JsonInput;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.SortedMap;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class SaleService {

    private final SaleRepository repo;
    private final Dates dates;
    private final Notifier notifier;
    private final TransactionTemplate tx;

    public SaleService(SaleRepository repo, Dates dates, PlatformTransactionManager txManager,
                       Notifier notifier) {
        this.repo = repo;
        this.dates = dates;
        this.notifier = notifier;
        this.tx = new TransactionTemplate(txManager);
    }

    public SaleResult create(SaleInput in) {
        SaleResult result = tx.execute(status -> doCreate(in));
        notifier.saleConfirmed(result);
        return result;
    }

    private SaleResult doCreate(SaleInput in) {
        SortedMap<Long, Long> wanted = in.aggregated();
        Map<Long, SaleRepository.ProductState> states = repo.findStates(wanted.keySet());
        for (Long id : wanted.keySet()) {
            SaleRepository.ProductState s = states.get(id);
            if (s == null || !s.active()) {
                throw notFound(id);
            }
        }
        List<SoldLine> lines = new ArrayList<>();
        List<LowStockItem> low = new ArrayList<>();
        long total = 0;
        for (Map.Entry<Long, Long> e : wanted.entrySet()) {
            long id = e.getKey();
            long q = e.getValue();
            List<SaleRepository.Updated> rows = repo.decrementStock(id, q);
            if (rows.isEmpty()) {
                SaleRepository.Current cur = repo.findCurrent(id).orElse(null);
                if (cur == null || !cur.active()) {
                    throw notFound(id);
                }
                throw ApiException.conflict("Stock insuficiente: " + cur.name() + " (disponible " + cur.stock() + ")");
            }
            SaleRepository.Updated u = rows.get(0);
            long subtotal = (long) u.price() * q;
            total += subtotal;
            lines.add(new SoldLine(u.id(), u.name(), Math.toIntExact(q), u.price(), subtotal));
            if (u.stock() <= u.minStock()) {
                low.add(new LowStockItem(u.id(), u.name(), u.stock(), u.minStock()));
            }
        }
        if (total > JsonInput.MAX_INT) {
            throw ApiException.invalid("Datos inválidos: el total de la venta supera el máximo permitido");
        }
        var createdAt = dates.nowBogota().toOffsetDateTime();
        int saleId = repo.insertSale(createdAt, total, in.paymentMethod());
        for (SoldLine l : lines) {
            repo.insertItem(saleId, l.productId(), l.quantity(), l.unitPrice(), l.subtotal());
        }
        return new SaleResult(saleId, total, createdAt, in.paymentMethod(), lines, low);
    }

    public List<SaleOut> list(String from, String to) {
        Dates.Range range = dates.resolveRange(from, to);
        Dates.Bounds b = Dates.bounds(range.from(), range.to());
        return repo.listBetween(b.start(), b.end());
    }

    private static ApiException notFound(long id) {
        return ApiException.notFound("Producto no encontrado (id " + id + ")");
    }
}
