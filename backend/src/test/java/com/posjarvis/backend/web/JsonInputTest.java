package com.posjarvis.backend.web;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.node.ObjectNode;

class JsonInputTest {

    private static final JsonMapper MAPPER = JsonMapper.builder().build();

    private static ObjectNode obj(String json) {
        return JsonInput.parseObject(json.getBytes(StandardCharsets.UTF_8), MAPPER);
    }

    private static void assertInvalid(Runnable r, String detail) {
        assertThatThrownBy(r::run).isInstanceOf(ApiException.class).hasMessage(detail)
                .satisfies(e -> assertThat(((ApiException) e).status()).isEqualTo(422));
    }

    @Test
    void cuerpoVacioONoObjeto() {
        String noObj = "Datos inválidos: el cuerpo debe ser un objeto JSON";
        assertInvalid(() -> JsonInput.parseObject(null, MAPPER), noObj);
        assertInvalid(() -> obj(""), noObj);
        assertInvalid(() -> obj("   \n "), noObj);
        assertInvalid(() -> obj("[]"), noObj);
        assertInvalid(() -> obj("null"), noObj);
        assertInvalid(() -> obj("5"), noObj);
        assertInvalid(() -> obj("\"x\""), noObj);
    }

    @Test
    void jsonInvalido() {
        String malo = "Datos inválidos: el cuerpo no es un JSON válido";
        assertInvalid(() -> obj("{\"name\": "), malo);
        assertInvalid(() -> obj("{} x"), malo);
        assertInvalid(() -> obj("{"), malo);
    }

    @Test
    void objetoValido() {
        assertThat(obj(" {\"a\": 1} ").get("a").asInt()).isEqualTo(1);
    }

    @Test
    void texto() {
        ObjectNode o = obj("{\"a\":\"  hola  \",\"v\":\"   \",\"n\":123,\"z\":null,\"l\":\"" + "x".repeat(81) + "\"}");
        assertThat(JsonInput.text(o, "a", "nombre", 80)).isEqualTo("hola");
        assertInvalid(() -> JsonInput.text(o, "falta", "nombre", 80), "Datos inválidos: nombre es obligatorio");
        assertInvalid(() -> JsonInput.text(o, "n", "nombre", 80), "Datos inválidos: nombre debe ser un texto");
        assertInvalid(() -> JsonInput.text(o, "z", "nombre", 80), "Datos inválidos: nombre debe ser un texto");
        assertInvalid(() -> JsonInput.text(o, "v", "nombre", 80), "Datos inválidos: nombre no puede estar vacío");
        assertInvalid(() -> JsonInput.text(o, "l", "nombre", 80),
                "Datos inválidos: nombre admite máximo 80 caracteres");
    }

    @Test
    void textoCuentaCodePoints() {
        ObjectNode o = obj("{\"a\":\"" + "😀".repeat(80) + "\"}");
        assertThat(JsonInput.text(o, "a", "nombre", 80)).hasSize(160);
        ObjectNode p = obj("{\"a\":\"" + "😀".repeat(81) + "\"}");
        assertInvalid(() -> JsonInput.text(p, "a", "nombre", 80),
                "Datos inválidos: nombre admite máximo 80 caracteres");
    }

    @Test
    void enteroEstricto() {
        ObjectNode o = obj("{\"ok\":2500,\"cero\":0,\"neg\":-1,\"s\":\"5\",\"d\":2500.5,\"d0\":1000.0,"
                + "\"t\":true,\"e\":1e3,\"nul\":null,\"big\":2147483648,\"huge\":99999999999999999999999}");
        assertThat(JsonInput.strictInt(o, "ok", "precio", null, 0, true)).isEqualTo(2500);
        assertInvalid(() -> JsonInput.strictInt(o, "x", "precio", null, 0, true), "Datos inválidos: precio es obligatorio");
        assertThat(JsonInput.strictInt(o, "x", "stock mínimo", 5, 0, false)).isEqualTo(5);
        for (String f : new String[] {"s", "d", "d0", "t", "e", "nul"}) {
            assertInvalid(() -> JsonInput.strictInt(o, f, "precio", null, 0, true),
                    "Datos inválidos: precio debe ser un número entero");
        }
        assertInvalid(() -> JsonInput.strictInt(o, "cero", "precio", null, 0, true),
                "Datos inválidos: precio debe ser mayor que 0");
        assertInvalid(() -> JsonInput.strictInt(o, "neg", "stock", null, 0, false),
                "Datos inválidos: stock debe ser mayor o igual que 0");
        assertInvalid(() -> JsonInput.strictInt(o, "big", "precio", null, 0, true),
                "Datos inválidos: precio debe ser menor o igual que 2147483647");
        assertInvalid(() -> JsonInput.strictInt(o, "huge", "precio", null, 0, true),
                "Datos inválidos: precio debe ser menor o igual que 2147483647");
        assertThat(JsonInput.strictInt(obj("{\"a\":2147483647}"), "a", "x", null, 0, true)).isEqualTo(2147483647);
    }

    @Test
    void enteroLaxo() {
        assertThat(JsonInput.laxInt(" 5")).isEqualTo(5L);
        assertThat(JsonInput.laxInt("+3")).isEqualTo(3L);
        assertThat(JsonInput.laxInt("01")).isEqualTo(1L);
        assertThat(JsonInput.laxInt("1.0")).isEqualTo(1L);
        assertThat(JsonInput.laxInt("-4")).isEqualTo(-4L);
        assertThat(JsonInput.laxInt("")).isNull();
        assertThat(JsonInput.laxInt("abc")).isNull();
        assertThat(JsonInput.laxInt("1.5")).isNull();
        assertThat(JsonInput.laxInt("99999999999999999999999")).isEqualTo(Long.MAX_VALUE);
        assertThat(JsonInput.laxInt("-99999999999999999999999")).isEqualTo(Long.MIN_VALUE);
    }

    @Test
    void idDeRuta() {
        assertThat(JsonInput.pathId("7")).isEqualTo(7L);
        assertInvalid(() -> JsonInput.pathId("abc"), "Datos inválidos: id debe ser un número entero");
        assertInvalid(() -> JsonInput.pathId("1.5"), "Datos inválidos: id debe ser un número entero");
    }
}
