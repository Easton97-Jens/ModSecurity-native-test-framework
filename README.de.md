# ModSecurity Native Test Framework

**Sprache:** [English](README.md) | Deutsch

Diese unabhängige Wartungslinie enthält Fälle, Runner, Normalizer und Berichte
für die vier nativen **C/C++-Connectoren**: Apache, NGINX, HAProxy HTX und
gepatchtes lighttpd. Der Connector-Produktcode bleibt im
[nativen Connector-Repository](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp).
Das Framework enthält Test- und Hilfssprachen einschließlich Python und C/C++;
im importierten nativen Quellbaum gibt es keine versionierten Rust-/Cargo-Dateien.

Ausgangspunkt ist der öffentliche [ursprüngliche Framework-master](https://github.com/Easton97-Jens/ModSecurity-test-Framework/commit/24a03c0ab1c7810ddeb93ff5536490212698f5c9).
Öffentliche Historie, Lizenz und Herkunft bleiben erhalten. Dessen Rust-Branches
und bisheriges Sonar-Projekt verbleiben im ursprünglichen Repository. Dieses
Repository verwendet `master` und ein eigenes [Sonar-Projekt](https://sonarcloud.io/project/overview?id=Easton97-Jens_ModSecurity-native-test-framework).

Automatic Analysis führt die Sonar-Analyse aus. Der Workflow kompiliert alle 48
nativen Framework-Quellen als Buildnachweis und prüft danach das Quality Gate
der offiziellen Sonar-GitHub-App für den exakten Commit, das Projekt und den PR
beziehungsweise master. Das Gate verwendet den bestehenden GitHub-Workflowtoken
mit lesendem Checkzugriff und steht direkt im Workflow-YAML. Die
Kompilierungsdatenbank dient als Buildnachweis; Automatic Analysis verwendet
seine eigene Konfiguration und ignoriert `sonar-project.properties`.
Siehe [Sonars Methodendokumentation](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/automatic-analysis).

Die Repository- und CI-Identitätsmigration wird geprüft. Der importierte
Quellcommit belegt keine erfolgreiche CI oder Laufzeitabnahme im neuen Repository.
MRTS bleibt ein getrenntes unverändertes Submodul. Die Parent-Übernahme erfolgt
nach Prüfung der Framework-Revision über den offiziellen Submodul-Updater.

Die übernommenen Publisher für CPython und gemeinsame Versionen bleiben auf das
ursprüngliche Repository begrenzt. Sie sind hier inaktiv, bis eine getrennt
geprüfte native Wartung samt Repository-Zugriff eingerichtet ist.

## Einstieg

- [Framework-Dokumentation](docs/README.de.md)
- [Architektur](docs/architecture.de.md)
- [Katalog und Fälle](docs/catalog-and-cases.de.md)
- [Framework-Contract-API](docs/framework-contract-api.de.md)
- [Testing und Evidence](docs/testing-and-evidence.de.md)
- [Connector-Integration](docs/connector-integration.de.md)
- [Entwicklung](docs/development.de.md)
- [Änderungsnachverfolgbarkeit](docs/change-traceability.de.md)
- [Variablen und Platzhalter](docs/reference/variables.de.md)
- [Glossar](docs/reference/glossary.de.md)

Die generierte [Coverage-Zusammenfassung](TEST-COVERAGE-SUMMARY.de.md) ist
eine bewusste Framework-Root-Ausnahme: Connector- und Framework-Checks
verwenden sie, und ihr Generator ist der einzige unterstützte Schreiber.

## Schnelle Validierung

```sh
make setup-dev
make quick-check
make check-documentation
```

Verwende explizite Werte für `FRAMEWORK_ROOT`, `CONNECTOR_ROOT`,
`BUILD_ROOT`, `SOURCE_ROOT`, `TMP_ROOT`, `LOG_ROOT` und `EVIDENCE_ROOT`
außerhalb von Git, wenn ein Befehl Repository- oder Runtime-Grenzen
überschreitet. Die Referenzdokumentation definiert Format, Defaults und
Sicherheitsregeln.

## Scope-Grenze

Connector-Repositories besitzen Host-Adapter, Konfiguration, Harnesses,
Capability-Manifeste, Runtime-Artefakte und Promotion-Entscheidungen. Das
Framework kann Fälle auswählen und berichten, leitet aber keine Host-
Unterstützung aus einem Starter-Check, generierten Bericht oder Exit-Code ab.

## Lizenz

Projekteigene Inhalte stehen unter der [Apache License, Version 2.0](LICENSE).
Für Inhalte Dritter gelten die jeweiligen Lizenzbedingungen.
