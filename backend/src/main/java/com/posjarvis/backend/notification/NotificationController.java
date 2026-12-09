package com.posjarvis.backend.notification;

import com.posjarvis.backend.report.ReportService;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class NotificationController {

    private final ReportService reportService;
    private final Notifier notifier;

    public NotificationController(ReportService reportService, Notifier notifier) {
        this.reportService = reportService;
        this.notifier = notifier;
    }

    @PostMapping("/api/notifications/daily-summary")
    public ResponseEntity<Map<String, String>> dailySummary() {
        Map<String, Object> data = reportService.dailySummaryData();
        notifier.sendAsync("daily_summary", data);
        return ResponseEntity.accepted().body(Map.of("detail", "Resumen aceptado para envío"));
    }
}
