package com.posjarvis.backend.config;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;

class DatabaseUrlTest {

    @Test
    void convierteUrlPostgresql() {
        DatabaseUrl u = DatabaseUrl.parse("postgresql://postgres:pos@localhost:5432/pos");
        assertThat(u.jdbcUrl()).isEqualTo("jdbc:postgresql://localhost:5432/pos");
        assertThat(u.username()).isEqualTo("postgres");
        assertThat(u.password()).isEqualTo("pos");
    }

    @Test
    void postgresConPuertoPorDefectoClaveCodificadaYQuery() {
        DatabaseUrl u = DatabaseUrl.parse("postgres://u:p%40x@h/db?sslmode=require");
        assertThat(u.jdbcUrl()).isEqualTo("jdbc:postgresql://h:5432/db?sslmode=require");
        assertThat(u.username()).isEqualTo("u");
        assertThat(u.password()).isEqualTo("p@x");
    }

    @Test
    void vaciaFalla() {
        assertThatThrownBy(() -> DatabaseUrl.parse("")).hasMessage("Falta DATABASE_URL");
        assertThatThrownBy(() -> DatabaseUrl.parse(null)).hasMessage("Falta DATABASE_URL");
        assertThatThrownBy(() -> DatabaseUrl.parse("   ")).hasMessage("Falta DATABASE_URL");
    }

    @Test
    void jdbcTalCual() {
        DatabaseUrl u = DatabaseUrl.parse("jdbc:postgresql://x:1/y");
        assertThat(u).isEqualTo(new DatabaseUrl("jdbc:postgresql://x:1/y", null, null));
    }

    @Test
    void esquemaInvalido() {
        assertThatThrownBy(() -> DatabaseUrl.parse("mysql://a:b@h/db"))
                .hasMessage("DATABASE_URL debe empezar por postgresql://");
    }

    @Test
    void urlMalFormadaNoMuestraLaContrasena() {
        assertThatThrownBy(() -> DatabaseUrl.parse("postgresql://postgres:p ss#secreta@h:5432/railway"))
                .isInstanceOf(IllegalStateException.class)
                .hasNoCause()
                .message().doesNotContain("secreta").contains("DATABASE_URL no es una URL válida");
    }

    @Test
    void escapeInvalidoNoMuestraLaContrasena() {
        assertThatThrownBy(() -> DatabaseUrl.parse("postgresql://postgres:secreta%zz@h/db"))
                .isInstanceOf(IllegalStateException.class)
                .hasNoCause()
                .message().doesNotContain("secreta");
    }

    @Test
    void hostInvalido() {
        assertThatThrownBy(() -> DatabaseUrl.parse("postgresql://postgres:secreta@mi_host:5432/db"))
                .hasMessage("DATABASE_URL sin host válido");
    }
}
