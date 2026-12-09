package com.posjarvis.backend.report;

import com.posjarvis.backend.report.ReportRecords.ByPayment;
import com.posjarvis.backend.report.ReportRecords.LowStockRow;
import com.posjarvis.backend.report.ReportRecords.Summary;
import com.posjarvis.backend.report.ReportRecords.TopProduct;
import com.posjarvis.backend.time.Dates;
import com.posjarvis.backend.web.ApiException;
import com.posjarvis.backend.web.JsonInput;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.stereotype.Service;

@Service
public class ReportService {

    private final ReportRepository repo;
    private final Dates dates;

    public ReportService(ReportRepository repo, Dates dates) {
        this.repo = repo;
        this.dates = dates;
    }

    public Summary today() {
        LocalDate today = dates.todayBogota();
        Dates.Bounds b = Dates.bounds(today, today);
        Map<String, ReportRepository.PaymentTotal> by = repo.totalsByPayment(b.start(), b.end());
        long total = by.values().stream().mapToLong(ReportRepository.PaymentTotal::total).sum();
        long count = by.values().stream().mapToLong(ReportRepository.PaymentTotal::count).sum();
        return new Summary(today.toString(), total, count, repo.lowStock().size(),
                new ByPayment(amount(by, "efectivo"), amount(by, "tarjeta"), amount(by, "transferencia")));
    }

    private static long amount(Map<String, ReportRepository.PaymentTotal> by, String key) {
        ReportRepository.PaymentTotal t = by.get(key);
        return t == null ? 0 : t.total();
    }

    public Map<String, Object> dailySummaryData() {
        Summary s = today();
        List<Map<String, Object>> low = new ArrayList<>();
        for (LowStockRow r : repo.lowStock()) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("name", r.name());
            m.put("stock", r.stock());
            m.put("min_stock", r.min_stock());
            low.add(m);
        }
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("date", s.date());
        data.put("total", s.total());
        data.put("sales_count", s.sales_count());
        data.put("low_stock", low);
        return data;
    }

    public List<TopProduct> top(String from, String to, String limit) {
        int n = 5;
        if (limit != null) {
            Long v = JsonInput.laxInt(limit);
            if (v == null) {
                throw ApiException.invalid("límite", "debe ser un número entero");
            }
            if (v < 1) {
                throw ApiException.invalid("límite", "debe ser mayor o igual que 1");
            }
            if (v > 50) {
                throw ApiException.invalid("límite", "debe ser menor o igual que 50");
            }
            n = v.intValue();
        }
        Dates.Range range = dates.resolveRange(from, to);
        Dates.Bounds b = Dates.bounds(range.from(), range.to());
        return repo.topProducts(b.start(), b.end(), n);
    }
}
