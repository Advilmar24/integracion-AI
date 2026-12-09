package com.posjarvis.backend.sale;

import java.time.OffsetDateTime;
import java.util.List;

public final class SaleRecords {

    private SaleRecords() {
    }

    public record LowStockItem(int id, String name, int stock, int min_stock) {
    }

    public record SaleCreated(int sale_id, long total, String created_at, List<LowStockItem> low_stock) {
    }

    public record SaleItemOut(int product_id, String product_name, int quantity, int unit_price, int subtotal) {
    }

    public record SaleOut(int id, String created_at, int total, String payment_method, List<SaleItemOut> items) {
    }

    public record SoldLine(int productId, String name, int quantity, int unitPrice, long subtotal) {
    }

    public record SaleResult(int saleId, long total, OffsetDateTime createdAt, String paymentMethod,
                             List<SoldLine> lines, List<LowStockItem> lowStock) {
    }
}
