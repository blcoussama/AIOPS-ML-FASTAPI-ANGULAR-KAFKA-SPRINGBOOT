# Construction : Maven Wrapper et JDK 21 (les tests tournent dans l'intégration continue)
FROM eclipse-temurin:21-jdk AS construction
WORKDIR /src
COPY .mvn/ .mvn/
COPY mvnw pom.xml ./
RUN ./mvnw -B -ntp -q dependency:go-offline
COPY src/ src/
RUN ./mvnw -B -ntp -q package -DskipTests && cp target/simulateur-*.jar /src/simulateur.jar

# Exécution : JRE 21 seul, utilisateur sans droits
FROM eclipse-temurin:21-jre
WORKDIR /app
RUN useradd --system --uid 1001 simulateur
COPY --from=construction /src/simulateur.jar simulateur.jar
USER simulateur
ENTRYPOINT ["java", "-jar", "/app/simulateur.jar"]
