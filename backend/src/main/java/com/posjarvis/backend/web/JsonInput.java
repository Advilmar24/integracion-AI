package com.posjarvis.backend.web;

import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.util.regex.Pattern;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.node.ObjectNode;

/** Validación manual del cuerpo JSON y de parámetros, con los mensajes del contrato. */
public final class JsonInput {

    public static final long MAX_INT = 2147483647L;
    private static final Pattern LAX_INT = Pattern.compile("[+-]?[0-9]+(\\.0*)?");
    private static final BigInteger LONG_MAX = BigInteger.valueOf(Long.MAX_VALUE);
    private static final BigInteger LONG_MIN = BigInteger.valueOf(Long.MIN_VALUE);

    private JsonInput() {
    }

    public static ObjectNode parseObject(byte[] body, JsonMapper mapper) {
        if (body == null || new String(body, StandardCharsets.UTF_8).isBlank()) {
            throw ApiException.invalid("Datos inválidos: el cuerpo debe ser un objeto JSON");
        }
        JsonNode node;
        try {
            node = mapper.readerFor(JsonNode.class)
                    .with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
                    .readValue(body);
        } catch (JacksonException e) {
            throw ApiException.invalid("Datos inválidos: el cuerpo no es un JSON válido");
        }
        if (node == null || !node.isObject()) {
            throw ApiException.invalid("Datos inválidos: el cuerpo debe ser un objeto JSON");
        }
        return (ObjectNode) node;
    }

    public static String text(ObjectNode o, String field, String label, int max) {
        JsonNode node = o.get(field);
        if (node == null) {
            throw ApiException.invalid(label, "es obligatorio");
        }
        if (!node.isString()) {
            throw ApiException.invalid(label, "debe ser un texto");
        }
        String value = node.stringValue().strip();
        int length = value.codePointCount(0, value.length());
        if (length == 0) {
            throw ApiException.invalid(label, "no puede estar vacío");
        }
        if (length > max) {
            throw ApiException.invalid(label, "admite máximo " + max + " caracteres");
        }
        return value;
    }

    public static int strictInt(ObjectNode o, String field, String label, Integer defaultValue, long min,
                                boolean exclusive) {
        JsonNode node = o.get(field);
        if (node == null) {
            if (defaultValue != null) {
                return defaultValue;
            }
            throw ApiException.invalid(label, "es obligatorio");
        }
        return strictInt(node, label, min, exclusive);
    }

    /** Valida un valor ya extraído (por ejemplo, un campo de un elemento del carrito). */
    public static int strictInt(JsonNode node, String label, long min, boolean exclusive) {
        if (!node.isIntegralNumber()) {
            throw ApiException.invalid(label, "debe ser un número entero");
        }
        BigInteger value = node.bigIntegerValue();
        BigInteger bound = BigInteger.valueOf(min);
        if (exclusive && value.compareTo(bound) <= 0) {
            throw ApiException.invalid(label, "debe ser mayor que " + min);
        }
        if (!exclusive && value.compareTo(bound) < 0) {
            throw ApiException.invalid(label, "debe ser mayor o igual que " + min);
        }
        if (value.compareTo(BigInteger.valueOf(MAX_INT)) > 0) {
            throw ApiException.invalid(label, "debe ser menor o igual que " + MAX_INT);
        }
        return value.intValueExact();
    }

    public static Long laxInt(String raw) {
        if (raw == null) {
            return null;
        }
        String s = raw.strip();
        if (!LAX_INT.matcher(s).matches()) {
            return null;
        }
        int dot = s.indexOf('.');
        String integer = dot >= 0 ? s.substring(0, dot) : s;
        if (integer.startsWith("+")) {
            integer = integer.substring(1);
        }
        BigInteger value = new BigInteger(integer);
        if (value.compareTo(LONG_MAX) > 0) {
            return Long.MAX_VALUE;
        }
        if (value.compareTo(LONG_MIN) < 0) {
            return Long.MIN_VALUE;
        }
        return value.longValue();
    }

    public static long pathId(String raw) {
        Long value = laxInt(raw);
        if (value == null) {
            throw ApiException.invalid("id", "debe ser un número entero");
        }
        return value;
    }
}
