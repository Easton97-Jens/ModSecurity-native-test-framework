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

Nur neues exaktes Repository/Projekt binden; alle bisherigen Scannerargumente, Quellumfang, das vollständige geschlossene Inventar mit 48 nativen Übersetzungseinheiten, Bereinigung, Fehlerweitergabe und Quality Gate erhalten. Gültige und abgewiesene Identitäten prüfen. Herkunft und zweisprachige Dokumentation erhalten.

## Untersuchte Alternativen

Eine Änderung an rust oder am alten Projekt würde eine andere Wartungslinie betreffen. Ein freier Projekt-Override oder übersprungenes Quality Gate würde Identitätsprüfungen verlieren. Beides wird verworfen.

## Implementierungsentscheidung

Zuerst den eng gebundenen nativen Diagnoseeinstieg vorbereiten, danach dessen unveränderlichen Commit im neuen Workflow pinnen. Die zwei bisher zugelassenen Parent-Einstiege während der Migration ausdrücklich begrenzt erhalten. Keine ungepinnte Action oder freie Repositoryfreigabe.

## Geänderte Dateien und Tests

Bestehende Diagnose-Action, kanonische Quelle und erzeugter Lock, exakte Workflowverträge, revisionsgleiche Fuzz-Quell-URL, Projekteigenschaften, gezielte Tests und README-Paar. Nur ein zweisprachiger Änderungsnachweis. Keine Erweiterung der Produkttestauswahl. Die übernommenen CPython-/Versionspublisher bleiben bis zur getrennten Wartungseinrichtung auf das ursprüngliche Repository begrenzt und hier inaktiv.

Während der Vorbereitung hat der Eigentümer Abhängigkeits-PR #1 integriert: master `1f0dee3e71734c0ad1fb6c620b9f6aa55a6214ad` enthält PyYAML 6.0.5 in den Entwicklungsanforderungen. Der Aufgabenbranch übernimmt diesen Merge und gleicht die bestehenden kanonischen/CI-Quell-Locks mit dieser bereits ausgewählten Version ab. Quellarchiv-URL und SHA-256 stammen aus den [offiziellen PyPI-Releasemetadaten](https://pypi.org/pypi/PyYAML/6.0.5/json). Die vier bestehenden isolierten Backend-Wheel-Pins bleiben fest; echte Quellinstallation und aktualisierte Abhängigkeitsprüfungen bleiben Liefergates. Ablehnungstests für falsche Quellen ändern weiterhin die tatsächlich ausgewählte Quelle.

Die einzige Änderung des Build-Manifests ist die geprüfte 6.0.5-Quell-URL. Dessen feste CI-Prüfsumme wird auf `4a8de2107204f552e9ada78847da8dabd1a7d2e82688c50ea1c9a6b15deeaaef` aktualisiert; weiterhin wird genau diese Datei verlangt, ohne Ausweichpfad oder übersprungene Prüfung. Die Installer-Implementierungen behalten ihre bisherigen Prüfsummen.

Die PR-CI erkannte vier veraltete Quellprüfsummen im bestehenden Inventar. Ausgeführt werden `python connector_suite/modsecurity_connector_ci/tools/update-inventory-bindings.py --apply`, danach dessen `--check`, gefolgt von `python connector_suite/modsecurity_connector_ci/tools/update-test-archive.py` und dessen `--check`. Alle vier Befehle bestehen. Ein unabhängiger Vorher-/Nachher-Vergleich bestätigt ausschließlich vier geänderte Quellbindungs-Hashes im Inventar; dessen 66 Ausführungsselektoren und 100 ausgeweitete Katalogfälle sind identisch. Das erneuerte Archiv behält 6.561 Spezialdefinitionen. Dies sind Katalogzahlen, keine neuen Ausführungen oder Runtime-PASS-Ergebnisse.

## Befehle und Ergebnisse

Erster öffentlicher Klon und Erstbefüllung des leeren Repositorys auf exaktem master24a geprüft; saubere Quellen und keine versionierten Rust-/Cargo-Dateien. Auf Quelle `3fb37e326e63ad83923e1ed428b4b42c4f498313` bestehen alle 127 gezielten Regressionen: 44 Node-Diagnosen, 5 feste Aufrufer, 21 Sonar-Umfangs-/Compilerverträge, 30 Workflow-Quellfälle, 14 kanonische Workflow-Pinfälle und 13 gemeinsame Pinfälle. Das native Inventar wird gegen jede Quelldatei geprüft; eine echte Compiler-Objekt-/Argumentprobe bleibt Pflicht. Kanonische Workflow-Erzeugung, Workflow-/CI-Vertrauensprüfungen und vier gezielte Dokumentationsprüfungen bestehen. Frühere fehlgeschlagene Fixture-/Migrationsversuche bleiben historisch erhalten; keine Ablehnungsprüfung wurde abgeschaltet. Der lokale Quick-Check überschritt das anfängliche Treiberbudget von 600 Sekunden und ist nicht qualifiziert. Ein vollständiger Lauf mit dem Repository-Budget von 25 Minuten und exakte Head-CI bleiben erforderlich; Ergebnisse werden im PR-Liefernachweis festgehalten.

Vor Übernahme von Abhängigkeits-PR #1 lief Offline-Python 3.15.3 mit PyYAML 6.0.3. Danach installiert eine getrennte Framework-Umgebung PyYAML 6.0.5 erfolgreich aus der geprüften Quelle über den unveränderten Repository-Installer. Deren 13 Quellinstaller-, 16 kanonische Python-Pin- und 13 gemeinsame Pinregressionen bestehen, ebenso Python-Abhängigkeits-/Versionsvertrag und Ruff-Prüfungen. Die abschließenden Identitätstests und exakte Head-CI müssen diesen aktualisierten Abhängigkeitsvertrag verwenden. Offline-Node ist 22.22.1; die GitHub-Action verlangt weiterhin Node 24, deshalb bleibt deren echte CI ein eigenes Gate.

## Sicherheitsauswirkung

Nur Migration der Konfigurationsidentität. Kein Befund oder Produktfix wird eingeführt; bestehende Scanner-Vertraulichkeit und Gates bleiben verpflichtend. Zugangsdaten bleiben im Dienst/Secret-Speicher, außerhalb von Git und Berichten.

## Dokumentation und Runtime-Evidenz

Die README-Herkunft nennt ursprüngliches Repository und exakten Importcommit. Diese Infrastrukturaufgabe beansprucht keine neue Connector-Laufzeitabnahme.

## Nicht ausgeführte Prüfungen

Authentifizierte CI-Analyse des neuen Projekts steht auf dem Migrations-Head noch aus. Die Repository-Secret-Namensmetadaten bestätigen SONAR_TOKEN; kein Zugangswert wird gelesen oder committet. Echte neue Projekt-CI und Review des aktuellen Heads bleiben erforderlich.

## Einschränkungen und Restrisiko

Ein grüner historischer Quellcommit ist kein grüner Lauf im neuen Repository. Die Parent-Übernahme über den offiziellen Updater ist ein getrennter späterer Schritt. Die Advisory bleibt privat.

## Finaler Diff- und Review-Status

Aufgabenbranch vorbereitet; Veröffentlichung, aktuelle Head-CI und reguläres Review bleiben Liefergates. Keine Framework-/Parent-Integration oder Pinumstellung wird behauptet.
