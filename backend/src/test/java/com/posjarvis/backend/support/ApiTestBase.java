package com.posjarvis.backend.support;

import static org.junit.jupiter.api.Assertions.fail;

import com.posjarvis.backend.seed.SeedData;
import com.posjarvis.backend.time.Dates;
import java.nio.charset.StandardCharsets;
import java.time.ZonedDateTime;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Import(TestClockConfig.class)
public abstract class ApiTestBase {

    public static final ZonedDateTime FIXED_NOW = ZonedDateTime.of(2026, 12, 9, 9, 15, 0, 0, Dates.BOGOTA);
    public static final String API_KEY = "clave-de-prueba";

    @Autowired
    protected MockMvc mvc;
    @Autowired
    protected JdbcTemplate jdbc;
    @Autowired
    protected MutableClock clock;

    @BeforeEach
    void resetDatabase() {
        String db = jdbc.queryForObject("select current_database()", String.class);
        if (db == null || !db.endsWith("_test")) {
            fail("La base de pruebas debe terminar en _test, no: " + db);
        }
        jdbc.execute("TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE");
        SeedData.insertProducts(jdbc);
        clock.set(FIXED_NOW);
    }

    protected void seedSales() {
        SeedData.insertSales(jdbc, FIXED_NOW);
    }

    private static MockHttpServletRequestBuilder withKey(MockHttpServletRequestBuilder b) {
        return b.header("X-API-Key", API_KEY);
    }

    protected MvcResult get(String url) throws Exception {
        return mvc.perform(withKey(MockMvcRequestBuilders.get(url))).andReturn();
    }

    protected MvcResult get(String url, Map<String, String> params) throws Exception {
        MockHttpServletRequestBuilder b = withKey(MockMvcRequestBuilders.get(url));
        params.forEach(b::param);
        return mvc.perform(b).andReturn();
    }

    protected MvcResult post(String url, String json) throws Exception {
        return mvc.perform(withKey(MockMvcRequestBuilders.post(url)).contentType(MediaType.APPLICATION_JSON)
                .content(json.getBytes(StandardCharsets.UTF_8))).andReturn();
    }

    protected MvcResult put(String url, String json) throws Exception {
        return mvc.perform(withKey(MockMvcRequestBuilders.put(url)).contentType(MediaType.APPLICATION_JSON)
                .content(json.getBytes(StandardCharsets.UTF_8))).andReturn();
    }

    protected MvcResult delete(String url) throws Exception {
        return mvc.perform(withKey(MockMvcRequestBuilders.delete(url))).andReturn();
    }

    protected static String body(MvcResult r) throws Exception {
        return r.getResponse().getContentAsString(StandardCharsets.UTF_8);
    }
}
