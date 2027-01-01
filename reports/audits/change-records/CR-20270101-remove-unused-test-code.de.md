# Change Record: CR-20270101-remove-unused-test-code

**Sprache:** [English](CR-20270101-remove-unused-test-code.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-remove-unused-test-code |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `a1b5cae2b1e315f4a8a3d2739c792257609630ae` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Der Connector hat den HAProxy-SPOP-Agenten nicht mehr. Tests, ein Quellleser und Diagnosen dafür lagen noch hier und schlugen fehl. Viele Funktionen und Konstanten in den Prüfungen und Werkzeugen werden außerdem nirgends aufgerufen, zum Beispiel frühere Regeln für Workflows, die längst zusammengelegt sind.

## Betroffene Komponenten und Sicherheitsgrenzen

Python-Code für Prüfungen, Berichte, Bereitstellung und Tests. Die Sicherheitsprüfung der Workflows verliert nur Regeln, die nicht aufgerufen wurden; die benutzten Regeln bleiben unverändert. Der NGINX-Root-Broker und die Apache-Adoptionsprüfung sind nicht berührt, weil ihre Quellen festgeschrieben sind.

## Akzeptanzkriterien

Alle Prüfungen und Tests, die vorher bestanden, bestehen weiterhin. Die generierte Konfigurationsreferenz bleibt bytegleich.

## Untersuchte Alternativen

Die unbenutzten Regeln stehen zu lassen, würde Prüfungen vortäuschen, die nicht laufen.

## Implementierungsentscheidung

Entfernt ist jede Funktion, Klasse und Konstante auf oberster Ebene, deren Name nur in der eigenen Definition vorkommt, wiederholt bis keine mehr übrig war. Einstiegspunkte, die der Connector oder andere Werkzeuge über den Namen aufrufen, bleiben.

## Geänderte Dateien und Tests

- `haproxy_spop_runtime_source.py` und der Test dazu, sieben Tests in `test_sonar_reliability_contract.py` und die SPOA-Fälle in `test_prepare_runtime_components.py`
- `check-ci-security-contract.py`, `connector_config_reference.py`, `check-generated-report-layout.py`, `check-common-versions.py`, `generate-case-matrix.py` und kleinere Teile weiterer Dateien
- Das neu erzeugte Testarchiv und die Inventarbindungen

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| 40 Lint-Ziele des Connectors mit diesem Framework | 0 | bestanden | None |
| 24 Lint-Ziele des Frameworks | 1 | 23 bestehen; zwei Tests von `test-live-matrix-contract` können in diesem Container nicht laufen | None |
| Testmodule des Connectors, die die geänderten Dateien benutzen, vorher und nachher | 1 | kein neuer Fehler; 14 Fehler zum entfernten SPOP-Agenten sind weg | None |
| Prüfsumme der 17 generierten Konfigurationsdokumente, vorher und nachher | 0 | gleich | None |

## Sicherheitsauswirkung

Es wurde keine Sicherheitskorrektur vorgenommen. Keine aktive Sicherheitsprüfung ändert sich; die entfernten Workflow-Regeln wurden nicht aufgerufen.

## Dokumentation und Runtime-Evidenz

Außer diesem Eintrag ändert sich keine Dokumentation. Es wurde keine kanonische Evidenz erzeugt.

## Nicht ausgeführte Prüfungen

Kein Live-Lauf mit einem Webserver. `test-live-matrix-contract` besteht in diesem Container nicht, mit und ohne diese Änderung; die CI führt es aus.

## Einschränkungen und Restrisiko

Der HAProxy-Smoke-Harness und die Auswahl im CRS-Profil nennen noch den SPOP-Agenten. Sie wechseln in einer eigenen Änderung auf HTX.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Whitespace und das Fehlen von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert; MRTS ist nicht berührt.
