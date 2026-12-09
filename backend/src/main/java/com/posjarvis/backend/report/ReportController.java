package com.posjarvis.backend.report;

import com.posjarvis.backend.report.ReportRecords.Summary;
import com.posjarvis.backend.report.ReportRecords.TopProduct;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ReportController {

    private final ReportService service;

    public ReportController(ReportService service) {
        this.service = service;
    }

    @GetMapping("/api/summary/today")
    public Summary today() {
        return service.today();
    }

    @GetMapping("/api/reports/top-products")
    public List<TopProduct> top(@RequestParam(name = "from", required = false) String from,
                                @RequestParam(name = "to", required = false) String to,
                                @RequestParam(name = "limit", required = false) String limit) {
        return service.top(from, to, limit);
    }
}
