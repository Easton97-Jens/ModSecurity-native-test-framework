# Change Record: CR-20261230-native-framework-identity

**Sprache:** [English](CR-20261230-native-framework-identity.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261230-native-framework-identity |
| Datum (UTC) | 2026-12-30 |

Vom Eigentümer freigegebene unabhängige native Framework-Wartungslinie aus öffentlichem master `24a03c0ab1c7810ddeb93ff5536490212698f5c9`.

## Motivation und Problemstellung

Das bestehende Sonar-Projekt hat rust als Hauptbranch; die Organisation verweigert master-Quality-Gate-Abfragen. Ein getrenntes Repository und Projekt halten beide Wartungslinien unabhängig.

## Betroffene Komponenten und Sicherheitsgrenzen

Nur Framework-Repository/-Projekt und exakte unveränderliche Workflowidentität. Parent-Produkt, Pins und MRTS bleiben unverändert. Altes Repository und dessen Rust-Branches bleiben unberührt.

## Akzeptanzkriterien

Nur neues exaktes Repository/Projekt binden; alle bisherigen Scannerargumente, Quellumfang, 49 native Übersetzungseinheiten, Bereinigung, Fehlerweitergabe und Quality Gate erhalten. Gültige und abgewiesene Identitäten prüfen. Herkunft und zweisprachige Dokumentation erhalten.

## Untersuchte Alternativen

Eine Änderung an rust oder am alten Projekt würde eine andere Wartungslinie betreffen. Ein freier Projekt-Override oder übersprungenes Quality Gate würde Identitätsprüfungen verlieren. Beides wird verworfen.

## Implementierungsentscheidung

Zuerst den eng gebundenen nativen Diagnoseeinstieg vorbereiten, danach dessen unveränderlichen Commit im neuen Workflow pinnen. Die zwei bisher zugelassenen Parent-Einstiege während der Migration ausdrücklich begrenzt erhalten. Keine ungepinnte Action oder freie Repositoryfreigabe.

## Geänderte Dateien und Tests

Bestehende Diagnose-Action, exakter Workflowvertrag/Lock, Projekteigenschaften, gezielte Tests und README-Paar. Nur ein zweisprachiger Änderungsnachweis. Keine Erweiterung der Produkttestauswahl.

## Befehle und Ergebnisse

Erster öffentlicher Klon und Erstbefüllung des leeren Repositorys auf exaktem master24a geprüft; saubere Quellen und keine versionierten Rust-/Cargo-Dateien. Gezielte Migrationsprüfung steht aus.

## Sicherheitsauswirkung

Nur Migration der Konfigurationsidentität. Kein Befund oder Produktfix wird eingeführt; bestehende Scanner-Vertraulichkeit und Gates bleiben verpflichtend. Zugangsdaten bleiben im Dienst/Secret-Speicher, außerhalb von Git und Berichten.

## Dokumentation und Runtime-Evidenz

Die README-Herkunft nennt ursprüngliches Repository und exakten Importcommit. Diese Infrastrukturaufgabe beansprucht keine neue Connector-Laufzeitabnahme.

## Nicht ausgeführte Prüfungen

Authentifizierte CI-Analyse des neuen Projekts steht noch aus: dessen Repository-Zugang muss der Kontoinhaber einrichten. Bestehende gezielte Offlinechecks laufen vor PR-Lieferung.

## Einschränkungen und Restrisiko

Ein grüner historischer Quellcommit ist kein grüner Lauf im neuen Repository. Die Parent-Übernahme über den offiziellen Updater ist ein getrennter späterer Schritt. Die Advisory bleibt privat.

## Finaler Diff- und Review-Status

Aufgabenbranch vorbereitet; Veröffentlichung, aktuelle Head-CI und reguläres Review bleiben Liefergates. Keine Framework-/Parent-Integration oder Pinumstellung wird behauptet.
