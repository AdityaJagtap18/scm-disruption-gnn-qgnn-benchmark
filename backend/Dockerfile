# Build context is the repository root (see infra/docker-compose.yml) so
# this can also copy infra/postgres/migrations into the image.
FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /build
COPY backend/pom.xml .
RUN mvn -B dependency:go-offline
COPY backend/src ./src
RUN mvn -B package -DskipTests

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
COPY --from=build /build/target/app-*.jar app.jar
COPY infra/postgres/migrations /infra-migrations
EXPOSE 8080
# Default heap cap for memory-constrained hosts; override via the JAVA_OPTS
# env var (e.g. a bigger box can unset or raise it).
ENV JAVA_OPTS="-Xmx256m -Xss512k"
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar app.jar"]
