package com.posjarvis.backend.sale;

import com.posjarvis.backend.web.ApiException;
import com.posjarvis.backend.web.JsonInput;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.SortedMap;
import java.util.TreeMap;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.node.ObjectNode;

public record SaleInput(String paymentMethod, List<Line> items) {

    public record Line(long productId, long quantity) {
    }

    private static final Set<String> METHODS = Set.of("efectivo", "tarjeta", "transferencia");

    public static SaleInput from(ObjectNode o) {
        JsonNode pm = o.get("payment_method");
        if (pm == null) {
            throw ApiException.invalid("método de pago", "es obligatorio");
        }
        if (!pm.isString() || !METHODS.contains(pm.stringValue())) {
            throw ApiException.invalid("método de pago", "debe ser efectivo, tarjeta o transferencia");
        }
        JsonNode items = o.get("items");
        if (items == null) {
            throw ApiException.invalid("carrito", "es obligatorio");
        }
        if (!items.isArray()) {
            throw ApiException.invalid("carrito", "debe ser una lista");
        }
        if (items.isEmpty()) {
            throw ApiException.invalid("carrito", "no puede estar vacío");
        }
        List<Line> lines = new ArrayList<>();
        for (JsonNode item : items) {
            if (!item.isObject()) {
                throw ApiException.invalid("carrito", "tiene un valor inválido");
            }
            JsonNode pid = item.get("product_id");
            if (pid == null) {
                throw ApiException.invalid("producto", "es obligatorio");
            }
            long productId = JsonInput.strictInt(pid, "producto", 1, false);
            JsonNode qty = item.get("quantity");
            if (qty == null) {
                throw ApiException.invalid("cantidad", "es obligatorio");
            }
            long quantity = JsonInput.strictInt(qty, "cantidad", 0, true);
            lines.add(new Line(productId, quantity));
        }
        return new SaleInput(pm.stringValue(), lines);
    }

    public SortedMap<Long, Long> aggregated() {
        SortedMap<Long, Long> map = new TreeMap<>();
        for (Line l : items) {
            map.merge(l.productId(), l.quantity(), Long::sum);
        }
        return map;
    }
}
