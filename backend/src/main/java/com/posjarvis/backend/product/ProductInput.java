package com.posjarvis.backend.product;

import com.posjarvis.backend.web.JsonInput;
import tools.jackson.databind.node.ObjectNode;

public record ProductInput(String name, String category, int price, int stock, int minStock) {

    public static ProductInput fromCreate(ObjectNode o) {
        return read(o, 5);
    }

    public static ProductInput fromUpdate(ObjectNode o) {
        return read(o, null);
    }

    private static ProductInput read(ObjectNode o, Integer defaultMinStock) {
        String name = JsonInput.text(o, "name", "nombre", 80);
        String category = JsonInput.text(o, "category", "categoría", 40);
        int price = JsonInput.strictInt(o, "price", "precio", null, 0, true);
        int stock = JsonInput.strictInt(o, "stock", "stock", null, 0, false);
        int minStock = JsonInput.strictInt(o, "min_stock", "stock mínimo", defaultMinStock, 0, false);
        return new ProductInput(name, category, price, stock, minStock);
    }
}
