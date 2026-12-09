package com.posjarvis.backend.report;

import com.fasterxml.jackson.annotation.JsonPropertyOrder;

public final class ReportRecords {

    private ReportRecords() {
    }

    @JsonPropertyOrder({"efectivo", "tarjeta", "transferencia"})
    public record ByPayment(long efectivo, long tarjeta, long transferencia) {
    }

    public record Summary(String date, long total, long sales_count, int low_stock_count, ByPayment by_payment) {
    }

    public record TopProduct(String name, long units, long revenue) {
    }

    public record LowStockRow(int id, String name, int stock, int min_stock) {
    }
}
