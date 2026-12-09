package com.posjarvis.backend.product;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Búsqueda tolerante (decisión 002-a): sin tildes, sin mayúsculas, con plurales simples. */
public final class SearchText {

    private SearchText() {
    }

    public static String normalize(String value) {
        String decomposed = Normalizer.normalize(value, Normalizer.Form.NFKD);
        String stripped = decomposed.replaceAll("\\p{M}", "");
        return stripped.toLowerCase(Locale.ROOT).strip().replaceAll("(?U)\\s+", " ");
    }

    public static List<String> variants(String term) {
        String t = normalize(term == null ? "" : term);
        if (t.isEmpty()) {
            return List.of();
        }
        List<String> out = new ArrayList<>();
        out.add(t);
        if (t.endsWith("es") && t.length() - 2 >= 3) {
            out.add(t.substring(0, t.length() - 2));
        }
        if (t.endsWith("s") && t.length() - 1 >= 3) {
            out.add(t.substring(0, t.length() - 1));
        }
        return out;
    }

    public static boolean matches(String name, List<String> variants) {
        String normalized = normalize(name);
        return variants.stream().anyMatch(normalized::contains);
    }
}
