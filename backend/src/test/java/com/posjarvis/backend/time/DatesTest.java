package com.posjarvis.backend.time;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.posjarvis.backend.web.ApiException;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import org.junit.jupiter.api.Test;

class DatesTest {

    private static Dates at(String instant) {
        return new Dates(Clock.fixed(Instant.parse(instant), ZoneOffset.UTC));
    }

    @Test
    void limitesDelDiaEnBogota() {
        LocalDate d = LocalDate.of(2026, 12, 9);
        Dates.Bounds b = Dates.bounds(d, d);
        assertThat(b.start().toInstant()).isEqualTo(Instant.parse("2026-12-09T05:00:00Z"));
        assertThat(b.end().toInstant()).isEqualTo(Instant.parse("2026-12-10T05:00:00Z"));
    }

    @Test
    void las1930DeBogotaCaenEnElMismoDia() {
        Dates dates = at("2026-12-10T00:30:00Z"); // 19:30 del 9 en Bogotá
        assertThat(dates.todayBogota()).isEqualTo(LocalDate.of(2026, 12, 9));
        assertThat(dates.nowBogota().getHour()).isEqualTo(19);
    }

    @Test
    void relojDespuesDeMedianocheUtcSigueSiendoElDiaAnterior() {
        assertThat(at("2026-12-10T03:00:00Z").todayBogota()).isEqualTo(LocalDate.of(2026, 12, 9));
        assertThat(at("2026-12-10T05:00:00Z").todayBogota()).isEqualTo(LocalDate.of(2026, 12, 10));
    }

    @Test
    void formatoIsoDeBogota() {
        OffsetDateTime t = OffsetDateTime.parse("2026-12-09T14:15:00.123456Z");
        assertThat(Dates.toBogotaIso(t)).isEqualTo("2026-12-09T09:15:00-05:00");
    }

    @Test
    void parseDayValidas() {
        assertThat(Dates.parseDay("2026-12-09", "fecha inicial")).isEqualTo(LocalDate.of(2026, 12, 9));
        assertThat(Dates.parseDay(null, "x")).isNull();
        assertThat(Dates.parseDay("", "x")).isNull();
        assertThat(Dates.parseDay("   ", "x")).isNull();
    }

    @Test
    void parseDayInvalidas() {
        for (String v : new String[] {"2026-13-01", "2026-02-30", "09/12/2026", "hoy", "2026-1-5",
                "2026-12-09T00:00:00", "2026-12-09\n", "٢٠٢٦-١٢-٠٩"}) {
            assertThatThrownBy(() -> Dates.parseDay(v, "fecha inicial"))
                    .as(v)
                    .isInstanceOf(ApiException.class)
                    .hasMessage("Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD");
        }
    }

    @Test
    void resolveRangeAusentesEsHoy() {
        Dates dates = at("2026-12-09T14:15:00Z");
        LocalDate hoy = LocalDate.of(2026, 12, 9);
        assertThat(dates.resolveRange(null, null)).isEqualTo(new Dates.Range(hoy, hoy));
        assertThat(dates.resolveRange("2026-12-01", "")).isEqualTo(new Dates.Range(LocalDate.of(2026, 12, 1), hoy));
    }

    @Test
    void resolveRangeInvertidoYOrdenDeErrores() {
        Dates dates = at("2026-12-09T14:15:00Z");
        assertThatThrownBy(() -> dates.resolveRange("2026-12-10", "2026-12-09"))
                .hasMessage("Datos inválidos: la fecha inicial no puede ser posterior a la final");
        assertThatThrownBy(() -> dates.resolveRange(null, "2026-12-08"))
                .hasMessage("Datos inválidos: la fecha inicial no puede ser posterior a la final");
        assertThatThrownBy(() -> dates.resolveRange("mal", "peor"))
                .hasMessage("Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD");
        assertThatThrownBy(() -> dates.resolveRange("2026-12-09", "peor"))
                .hasMessage("Datos inválidos: fecha final debe tener el formato AAAA-MM-DD");
    }
}
