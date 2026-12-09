package com.posjarvis.backend.product;

/** Componentes en snake_case a propósito: Jackson los serializa tal cual y en este orden. */
public record Product(int id, String name, String category, int price, int stock, int min_stock, boolean active) {
}
