package com.posjarvis.backend.config;

import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;

public record DatabaseUrl(String jdbcUrl, String username, String password) {

    public static DatabaseUrl parse(String url) {
        if (url == null || url.isBlank()) {
            throw new IllegalStateException("Falta DATABASE_URL");
        }
        String value = url.strip();
        if (value.startsWith("jdbc:")) {
            return new DatabaseUrl(value, null, null);
        }
        try {
            return fromUri(value);
        } catch (IllegalArgumentException e) {
            // Sin la causa ni el valor: el mensaje original incluye la URL completa, con la contraseña.
            throw new IllegalStateException(
                    "DATABASE_URL no es una URL válida (los caracteres especiales de la contraseña van codificados con %XX)");
        }
    }

    private static DatabaseUrl fromUri(String value) {
        URI uri = URI.create(value);
        if (uri.getHost() == null) {
            throw new IllegalStateException("DATABASE_URL sin host válido");
        }
        String scheme = uri.getScheme();
        if (!"postgresql".equals(scheme) && !"postgres".equals(scheme)) {
            throw new IllegalStateException("DATABASE_URL debe empezar por postgresql://");
        }
        String username = null;
        String password = null;
        String userInfo = uri.getRawUserInfo();
        if (userInfo != null) {
            int colon = userInfo.indexOf(':');
            if (colon >= 0) {
                username = decode(userInfo.substring(0, colon));
                password = decode(userInfo.substring(colon + 1));
            } else {
                username = decode(userInfo);
            }
        }
        int port = uri.getPort() == -1 ? 5432 : uri.getPort();
        String rawPath = uri.getRawPath() == null ? "" : uri.getRawPath();
        String jdbcUrl = "jdbc:postgresql://" + uri.getHost() + ":" + port + rawPath
                + (uri.getRawQuery() != null ? "?" + uri.getRawQuery() : "");
        return new DatabaseUrl(jdbcUrl, username, password);
    }

    private static String decode(String s) {
        return URLDecoder.decode(s.replace("+", "%2B"), StandardCharsets.UTF_8);
    }
}
