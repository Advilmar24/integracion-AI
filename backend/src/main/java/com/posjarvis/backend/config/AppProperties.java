package com.posjarvis.backend.config;

import java.util.Arrays;
import java.util.List;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app")
public record AppProperties(String databaseUrl, String apiKey, String notifierUrl, String webhookSecret,
                            String corsOrigins) {

    public List<String> corsOriginList() {
        if (corsOrigins == null) {
            return List.of("http://localhost:5173");
        }
        List<String> list = Arrays.stream(corsOrigins.split(","))
                .map(String::strip)
                .filter(s -> !s.isEmpty())
                .toList();
        return list.isEmpty() ? List.of("http://localhost:5173") : list;
    }

    public static boolean isBlank(String value) {
        return value == null || value.isBlank();
    }
}
