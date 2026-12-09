package com.posjarvis.backend;

import com.posjarvis.backend.seed.SeedData;
import com.posjarvis.backend.seed.Seeder;
import com.posjarvis.backend.time.Dates;
import java.util.Arrays;
import java.util.Set;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.context.ConfigurableApplicationContext;

@SpringBootApplication
@ConfigurationPropertiesScan
public class PosBackendApplication {

    static final String USAGE =
            "Uso: java -jar pos-backend.jar --seed --reset  (borra todos los datos y carga los datos de prueba)";

    public static void main(String[] args) {
        if (Arrays.asList(args).contains("--seed")) {
            if (args.length != 2 || !new java.util.HashSet<>(Arrays.asList(args)).equals(Set.of("--seed", "--reset"))) {
                System.out.println(USAGE);
                System.exit(2);
            }
            int code = runSeed(args);
            System.exit(code);
        }
        SpringApplication.run(PosBackendApplication.class, args);
    }

    private static int runSeed(String[] args) {
        try (ConfigurableApplicationContext ctx = new SpringApplicationBuilder(PosBackendApplication.class)
                .web(WebApplicationType.NONE).run(args)) {
            int products = ctx.getBean(Seeder.class).reset(ctx.getBean(Dates.class).nowBogota());
            System.out.println("Base de datos reiniciada: " + products + " productos y "
                    + SeedData.SALES.size() + " ventas cargados.");
            return 0;
        } catch (Exception e) {
            Throwable root = e;
            while (root.getCause() != null) {
                root = root.getCause();
            }
            System.err.println("No se pudo reiniciar la base: " + root.getMessage());
            return 1;
        }
    }
}
