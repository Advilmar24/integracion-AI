package com.posjarvis.backend.sale;

import com.posjarvis.backend.sale.SaleRecords.SaleCreated;
import com.posjarvis.backend.sale.SaleRecords.SaleOut;
import com.posjarvis.backend.sale.SaleRecords.SaleResult;
import com.posjarvis.backend.time.Dates;
import com.posjarvis.backend.web.JsonInput;
import java.util.List;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.databind.json.JsonMapper;

@RestController
@RequestMapping("/api/sales")
public class SaleController {

    private final SaleService service;
    private final JsonMapper mapper;

    public SaleController(SaleService service, JsonMapper mapper) {
        this.service = service;
        this.mapper = mapper;
    }

    @PostMapping
    public ResponseEntity<SaleCreated> create(@RequestBody(required = false) byte[] body) {
        SaleInput in = SaleInput.from(JsonInput.parseObject(body, mapper));
        SaleResult r = service.create(in);
        return ResponseEntity.status(201)
                .body(new SaleCreated(r.saleId(), r.total(), Dates.toBogotaIso(r.createdAt()), r.lowStock()));
    }

    @GetMapping
    public List<SaleOut> list(@RequestParam(name = "from", required = false) String from,
                              @RequestParam(name = "to", required = false) String to) {
        return service.list(from, to);
    }
}
