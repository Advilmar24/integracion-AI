package com.posjarvis.backend.product;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import org.junit.jupiter.api.Test;

class SearchTextTest {

    @Test
    void normalizeEspaciosYMayusculas() {
        assertThat(SearchText.normalize("  Café   250 G ")).isEqualTo("cafe 250 g");
    }

    @Test
    void normalizeTildesYEnie() {
        assertThat(SearchText.normalize("CAFÉ")).isEqualTo("cafe");
        assertThat(SearchText.normalize("Ñame")).isEqualTo("name");
    }

    @Test
    void variants() {
        assertThat(SearchText.variants("gaseosas")).isEqualTo(List.of("gaseosas", "gaseosa"));
        assertThat(SearchText.variants("limones")).isEqualTo(List.of("limones", "limon", "limone"));
        assertThat(SearchText.variants("gas")).isEqualTo(List.of("gas"));
        assertThat(SearchText.variants("")).isEmpty();
        assertThat(SearchText.variants("   ")).isEmpty();
        assertThat(SearchText.variants(null)).isEmpty();
    }

    @Test
    void matches() {
        assertThat(SearchText.matches("Café 250 g", SearchText.variants("cafes"))).isTrue();
        assertThat(SearchText.matches("Café 250 g", SearchText.variants("CAFÉ"))).isTrue();
        assertThat(SearchText.matches("Galletas", SearchText.variants("gas"))).isFalse();
        assertThat(SearchText.matches("Gaseosa 400 ml", SearchText.variants("gaseosas"))).isTrue();
        assertThat(SearchText.matches("Galletas", SearchText.variants("galleta"))).isTrue();
    }
}
