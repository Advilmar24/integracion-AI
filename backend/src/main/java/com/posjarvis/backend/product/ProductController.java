package com.posjarvis.backend.product;

import com.posjarvis.backend.web.JsonInput;
import java.util.List;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.databind.json.JsonMapper;

@RestController
@RequestMapping("/api/products")
public class ProductController {

    private final ProductService service;
    private final JsonMapper mapper;

    public ProductController(ProductService service, JsonMapper mapper) {
        this.service = service;
        this.mapper = mapper;
    }

    @GetMapping("/low-stock")
    public List<Product> lowStock() {
        return service.lowStock();
    }

    @GetMapping
    public List<Product> list(@RequestParam(name = "name", required = false) String name) {
        return service.list(name);
    }

    @PostMapping
    public ResponseEntity<Product> create(@RequestBody(required = false) byte[] body) {
        ProductInput in = ProductInput.fromCreate(JsonInput.parseObject(body, mapper));
        return ResponseEntity.status(201).body(service.create(in));
    }

    @PutMapping("/{id}")
    public Product update(@PathVariable("id") String id, @RequestBody(required = false) byte[] body) {
        long productId = JsonInput.pathId(id);
        ProductInput in = ProductInput.fromUpdate(JsonInput.parseObject(body, mapper));
        return service.update(productId, in);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable("id") String id) {
        service.deactivate(JsonInput.pathId(id));
        return ResponseEntity.noContent().build();
    }
}
