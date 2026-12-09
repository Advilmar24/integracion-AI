FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /src
COPY pom.xml .
COPY src ./src
RUN mvn -B -q -Dmaven.test.skip=true package

FROM eclipse-temurin:21-jre
WORKDIR /app
COPY --from=build /src/target/pos-backend.jar app.jar
CMD ["java", "-XX:MaxRAMPercentage=75", "-jar", "/app/app.jar"]
