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

Nur neues exaktes Repository/Projekt binden. Das vollständige geschlossene Inventar mit 48 nativen Übersetzungseinheiten und dessen Herkunft erhalten. Die vom Eigentümer ausgewählte Automatic Analysis behalten und das Quality Gate ihrer offiziellen App für den exakten Commit, das Projekt und den PR-/master-Kontext prüfen. Fehlerweitergabe und begrenzte Zugangsnutzung erhalten. Gültige und abgewiesene Identitäten sowie zweisprachige Dokumentation prüfen.

## Untersuchte Alternativen

Eine Änderung an rust oder am alten Projekt würde eine andere Wartungslinie betreffen. Ein freier Projekt-Override oder übersprungenes Quality Gate würde Identitätsprüfungen verlieren. Beides wird verworfen.

## Implementierungsentscheidung

Den eng gebundenen Diagnoseeinstieg und zwei exakte bisherige Parent-Aufrufer zur Kompatibilität erhalten. Der Framework-Workflow folgt der ausdrücklichen Automatic-Analysis-Auswahl des Eigentümers: alle nativen Quellen kompilieren, danach den Check der offiziellen Sonar-GitHub-App über GitHubs API lesen. Das Gate bindet App-ID 12526, Slug sonarqubecloud, Eigentümer SonarSource und das Projekt; zusätzlich prüft es exakte Head-SHA, PR-/master-Ziel-URL und erfolgreiches Quality Gate. Fehlende, mehrdeutige, veraltete oder fehlgeschlagene Ergebnisse bestehen nicht. Lesende contents-/checks-Rechte und zehn Minuten Deadline begrenzen den Aufruf. Beide Workflowprüfer erzwingen denselben vollständigen Quellen-/Zugangsvertrag samt fester Prüfsumme des Inline-Programms. Die allgemeine Token-Erlaubnisliste bleibt unverändert.

## Geänderte Dateien und Tests

Bestehende Diagnose-Action, kanonische Quelle und erzeugter Lock, Inline-Gate für Automatic Analysis, beide Workflowprüfer, revisionsgleiche Fuzz-Quell-URL, Projekteigenschaften, gezielte Tests und README-Paar. Nur ein zweisprachiger Änderungsnachweis. Erzeugte Inventar-/Archivansichten folgen ihren bestehenden Generatoren. Keine Erweiterung der Produkttestauswahl. Die übernommenen CPython-/Versionspublisher bleiben bis zur getrennten Wartungseinrichtung auf das ursprüngliche Repository begrenzt und hier inaktiv.

Während der Vorbereitung hat der Eigentümer Abhängigkeits-PR #1 integriert: master `1f0dee3e71734c0ad1fb6c620b9f6aa55a6214ad` enthält PyYAML 6.0.5 in den Entwicklungsanforderungen. Der Aufgabenbranch übernimmt diesen Merge und gleicht die bestehenden kanonischen/CI-Quell-Locks mit dieser bereits ausgewählten Version ab. Quellarchiv-URL und SHA-256 stammen aus den [offiziellen PyPI-Releasemetadaten](https://pypi.org/pypi/PyYAML/6.0.5/json). Die vier bestehenden isolierten Backend-Wheel-Pins bleiben fest; echte Quellinstallation und aktualisierte Abhängigkeitsprüfungen bleiben Liefergates. Ablehnungstests für falsche Quellen ändern weiterhin die tatsächlich ausgewählte Quelle.

Die einzige Änderung des Build-Manifests ist die geprüfte 6.0.5-Quell-URL. Dessen feste CI-Prüfsumme wird auf `4a8de2107204f552e9ada78847da8dabd1a7d2e82688c50ea1c9a6b15deeaaef` aktualisiert; weiterhin wird genau diese Datei verlangt, ohne Ausweichpfad oder übersprungene Prüfung. Die Installer-Implementierungen behalten ihre bisherigen Prüfsummen.

Die PR-CI erkannte vier veraltete Quellprüfsummen im bestehenden Inventar. Ausgeführt werden `python connector_suite/modsecurity_connector_ci/tools/update-inventory-bindings.py --apply`, danach dessen `--check`, gefolgt von `python connector_suite/modsecurity_connector_ci/tools/update-test-archive.py` und dessen `--check`. Alle vier Befehle bestehen. Ein unabhängiger Vorher-/Nachher-Vergleich bestätigt ausschließlich vier geänderte Quellbindungs-Hashes im Inventar; dessen 66 Ausführungsselektoren und 100 ausgeweitete Katalogfälle sind identisch. Das erneuerte Archiv behält 6.561 Spezialdefinitionen. Dies sind Katalogzahlen, keine neuen Ausführungen oder Runtime-PASS-Ergebnisse.

## Befehle und Ergebnisse

Erster öffentlicher Klon und Erstbefüllung des leeren Repositorys auf exaktem master24a geprüft; saubere Quellen und keine versionierten Rust-/Cargo-Dateien. Auf dem endgültigen Automatic-Analysis-Kandidaten bestehen alle 179 gezielten Regressionen: 58 Node-Diagnose-/Gatetests, 5 feste Aufrufer, 21 Sonar-Umfangs-/Compilerverträge, 30 Workflow-Quellfälle, 14 kanonische Workflow-Pinfälle, 13 gemeinsame Pinfälle, 13 Quellinstallerfälle, 16 kanonische Python-Pinfälle und 9 allgemeine Workflowfälle. Das echte Inline-Gate läuft offline mit virtueller Zeit/HTTP; geprüft werden auch falsche App, Commit, Projekt, PR, Abschlussstatus, fehlendes Ergebnis und Zeitüberschreitung. Beide vollständigen Workflow-/CI-Prüfer, kanonische Pinprüfungen, Abhängigkeits-/Versionsprüfungen, vier gezielte Dokumentationsprüfungen und begrenzte Ruff-Prüfungen bestehen. Das native Inventar wird gegen jede Quelldatei geprüft; die echte Compiler-Objekt-/Argumentprobe bleibt Pflicht.

Frühere fehlgeschlagene Fixture-/Migrationsversuche und einzelne Fehler des Ein-Sekunden-Zeittests bleiben historisch erhalten; der unveränderte Zeittest bestand ebenfalls in der vollständigen Python-Pin-Suite mit 16 Tests. Alle Versuche bleiben erhalten. Lokale vollständige Quick-Checks erschöpften das anfängliche Budget von 600 und spätere Budgets von 1.500 Sekunden und gelten nicht als PASS. Der vollständige gehostete scaffold-lint auf b3b8b1e bestand; der endgültige Head muss seine eigene vollständige CI bestehen. Keine Ablehnungsprüfung oder Zeitgrenze wurde abgeschwächt.

Vor Übernahme von Abhängigkeits-PR #1 lief Offline-Python 3.15.3 mit PyYAML 6.0.3. Danach installiert eine getrennte Framework-Umgebung PyYAML 6.0.5 erfolgreich aus der geprüften Quelle über den unveränderten Repository-Installer. Die abschließenden lokalen Prüfungen verwenden diesen aktualisierten Abhängigkeitsvertrag. Offline-Node ist 22.22.1. Die erhaltene bisherige Diagnose-Action deklariert Node 24; das neue Inline-Gate nutzt die Node-Laufzeit des gehosteten Runners und benötigt weiterhin seinen eigenen echten CI-Nachweis.

## Sicherheitsauswirkung

Nur Migration der Konfigurationsidentität. Kein Befund oder Produktfix wird eingeführt; bestehende Scanner-Vertraulichkeit und Gates bleiben verpflichtend. Zugangsdaten bleiben im Dienst/Secret-Speicher, außerhalb von Git und Berichten.

## Dokumentation und Runtime-Evidenz

Die README-Herkunft nennt ursprüngliches Repository und exakten Importcommit. Diese Infrastrukturaufgabe beansprucht keine neue Connector-Laufzeitabnahme.

## Nicht ausgeführte Prüfungen

Das endgültige Automatic-Analysis-Gate benötigt einen echten aktuellen Head-CI-Lauf und Review. Es nutzt den eingebauten lesenden GitHub-Token. Der bisherige manuelle Scanner kollidierte mit Automatic Analysis; sein Fehler bleibt historisch erhalten und wird durch das ausdrücklich ausgewählte automatische Gate ersetzt. Auf b3b8b1e bestanden die getrennte Kompilierung aller 48 nativen Einheiten und alle CI-Checks außer dem Scanner. Die CI des ersten Automatic-Gate-Heads zeigte einen direkten CLI-Import ohne Framework-Wurzel bei fehlendem PYTHONPATH. Der Prüfer lädt nun seine eigene Repository-Wurzel ausdrücklich; seine bestehende CLI-Regression entfernt PYTHONPATH und aktiviert PYTHONSAFEPATH. Dies ersetzt nicht die Prüfungen des endgültigen Heads.

## Einschränkungen und Restrisiko

Ein grüner historischer Quellcommit ist kein grüner Lauf im neuen Repository. Automatic Analysis ignoriert sonar-project.properties und importiert weder diese Kompilierungsdatenbank noch Coverage; nativer Build und App-Analyse sind getrennte Nachweise. Die Parent-Übernahme über den offiziellen Updater ist ein getrennter späterer Schritt. Die Advisory bleibt privat.

## Finaler Diff- und Review-Status

Als Framework-Draft-PR #2 veröffentlicht. Der Automatic-Analysis-Folgepatch benötigt noch aktuelle Head-CI und reguläres Review. Keine Framework-/Parent-Integration oder Pinumstellung wird behauptet.
