package com.posjarvis.backend.product;

import com.posjarvis.backend.web.ApiException;
import com.posjarvis.backend.web.JsonInput;
import java.util.List;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ProductService {

    private static final String NOT_FOUND = "Producto no encontrado";

    private final ProductRepository repository;

    public ProductService(ProductRepository repository) {
        this.repository = repository;
    }

    public List<Product> list(String name) {
        List<Product> products = repository.listActive();
        List<String> variants = SearchText.variants(name);
        if (variants.isEmpty()) {
            return products;
        }
        return products.stream().filter(p -> SearchText.matches(p.name(), variants)).toList();
    }

    public List<Product> lowStock() {
        return repository.listLowStock();
    }

    @Transactional
    public Product create(ProductInput in) {
        ensureUniqueName(in.name(), null);
        try {
            return repository.insert(in);
        } catch (DuplicateKeyException e) {
            throw ApiException.conflict("Ya existe un producto con el nombre «" + in.name() + "»");
        }
    }

    @Transactional
    public Product update(long id, ProductInput in) {
        Product current = findActive(id);
        ensureUniqueName(in.name(), current.id());
        try {
            return repository.update(id, in);
        } catch (DuplicateKeyException e) {
            throw ApiException.conflict("Ya existe un producto con el nombre «" + in.name() + "»");
        }
    }

    @Transactional
    public void deactivate(long id) {
        if (!inRange(id) || repository.deactivate(id) == 0) {
            throw ApiException.notFound(NOT_FOUND);
        }
    }

    private Product findActive(long id) {
        if (!inRange(id)) {
            throw ApiException.notFound(NOT_FOUND);
        }
        return repository.findById(id).filter(Product::active)
                .orElseThrow(() -> ApiException.notFound(NOT_FOUND));
    }

    private static boolean inRange(long id) {
        return id >= 1 && id <= JsonInput.MAX_INT;
    }

    private void ensureUniqueName(String name, Integer excludeId) {
        String key = SearchText.normalize(name);
        for (Product p : repository.listAll()) {
            if ((excludeId == null || p.id() != excludeId) && SearchText.normalize(p.name()).equals(key)) {
                throw ApiException.conflict(p.active()
                        ? "Ya existe un producto con el nombre «" + p.name() + "»"
                        : "Ya existe un producto inactivo con el nombre «" + p.name() + "»");
            }
        }
    }
}
