package com.posjarvis.backend.time;

import com.posjarvis.backend.web.ApiException;
import java.time.Clock;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import org.springframework.stereotype.Component;

@Component
public class Dates {

    public static final ZoneId BOGOTA = ZoneId.of("America/Bogota");
    private static final DateTimeFormatter ISO_BOGOTA = DateTimeFormatter.ofPattern("uuuu-MM-dd'T'HH:mm:ssxxx");

    public record Bounds(OffsetDateTime start, OffsetDateTime end) {
    }

    public record Range(LocalDate from, LocalDate to) {
    }

    private final Clock clock;

    public Dates(Clock clock) {
        this.clock = clock;
    }

    public ZonedDateTime nowBogota() {
        return ZonedDateTime.now(clock).withZoneSameInstant(BOGOTA);
    }

    public LocalDate todayBogota() {
        return nowBogota().toLocalDate();
    }

    public static OffsetDateTime dayStart(LocalDate d) {
        return d.atStartOfDay(BOGOTA).toOffsetDateTime();
    }

    public static Bounds bounds(LocalDate from, LocalDate to) {
        return new Bounds(dayStart(from), dayStart(to.plusDays(1)));
    }

    public static String toBogotaIso(OffsetDateTime t) {
        return t.atZoneSameInstant(BOGOTA).truncatedTo(ChronoUnit.SECONDS).format(ISO_BOGOTA);
    }

    public static LocalDate parseDay(String v, String label) {
        if (v == null || v.isBlank()) {
            return null;
        }
        if (v.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}")) {
            try {
                return LocalDate.parse(v, DateTimeFormatter.ISO_LOCAL_DATE);
            } catch (DateTimeParseException e) {
                // cae al error de formato
            }
        }
        throw ApiException.invalid(label, "debe tener el formato AAAA-MM-DD");
    }

    public Range resolveRange(String from, String to) {
        LocalDate f = parseDay(from, "fecha inicial");
        LocalDate t = parseDay(to, "fecha final");
        LocalDate today = null;
        if (f == null || t == null) {
            today = todayBogota();
        }
        if (f == null) {
            f = today;
        }
        if (t == null) {
            t = today;
        }
        if (f.isAfter(t)) {
            throw ApiException.invalid("Datos inválidos: la fecha inicial no puede ser posterior a la final");
        }
        return new Range(f, t);
    }
}
