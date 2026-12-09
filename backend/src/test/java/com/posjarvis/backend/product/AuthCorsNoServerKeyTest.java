package com.posjarvis.backend.product;

import static org.assertj.core.api.Assertions.assertThat;

import com.posjarvis.backend.support.ApiTestBase;
import org.junit.jupiter.api.Test;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;

@TestPropertySource(properties = "app.api-key=")
class AuthCorsNoServerKeyTest extends ApiTestBase {

    @Test
    void servidorSinClaveRechazaTodo() throws Exception {
        for (String key : new String[] {null, "", "cualquiera"}) {
            var req = MockMvcRequestBuilders.get("/api/products");
            if (key != null) {
                req.header("X-API-Key", key);
            }
            MvcResult r = mvc.perform(req).andReturn();
            assertThat(r.getResponse().getStatus()).isEqualTo(401);
            assertThat(body(r)).isEqualTo("{\"detail\":\"Falta la clave o es incorrecta\"}");
        }
    }
}
