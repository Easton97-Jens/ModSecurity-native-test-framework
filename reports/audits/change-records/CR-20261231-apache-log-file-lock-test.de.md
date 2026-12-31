# Change Record: CR-20261231-apache-log-file-lock-test

**Sprache:** [English](CR-20261231-apache-log-file-lock-test.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-apache-log-file-lock-test |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `075daef5b600d07217d1991964836240196bc90f` |
| Issue oder Pull Request | Bei Erstellung des Records keiner |

## Motivation und Problemstellung

Der Apache-Connector sperrt die Logdatei-Tabelle von libModSecurity, während
Regelsätze zusammengeführt oder freigegeben werden und während die Bibliothek ein
Log schreiben kann. Kein automatischer Test prüfte diese Sperre.

## Betroffene Komponenten und Sicherheitsgrenzen

Das native Apache-Harness für Regelsätze, sein Runner, ein Lint-Ziel und der
statische Vertragstest. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

- Das Harness schlägt bei einem Connector ohne Sperre fehl und bei einem, der nur
  Zusammenführen, Freigabe und Audit-Log sperrt.
- Es besteht mit dem Connector mit vollständiger Sperre.
- Zwei Anfragen können die Bibliothek weiterhin parallel nutzen.
- Das Harness läuft bei jedem Lint des Connector-Repositorys.

## Untersuchte Alternativen

Ein Lasttest gegen einen echten Server wurde verworfen, weil er langsam ist und den
Fehler nur zufällig findet. Ein neuer Standardfall wurde verworfen, weil die Grenze
von 100 Standardfällen erreicht ist.

## Implementierungsentscheidung

Zwei Threads treffen sich in den Stubs der nativen Aufrufe. Der erste wartet dort
auf den zweiten. Ein Zusammenführen oder eine Freigabe darf keinen anderen Aufruf
treffen. Zwei Anfragen müssen sich treffen. Ein verpasstes Treffen kann einen Fehler
nur verdecken, daher meldet ein langsamer Rechner keinen falschen Fehler. Der Runner
schlägt auch fehl, wenn eine Connector-Quelle die Bibliothek ohne den Sperr-Header
aufruft. Das Lint-Ziel führt das Harness jetzt immer aus statt nur auf Anforderung.
Ein Host ohne Apache-Entwicklungsdateien meldet es weiterhin als blockiert.

## Geänderte Dateien und Tests

Geändert: `apache_rules_set_cleanup.c`, `check-apache-rules-set-cleanup.sh`,
`connector.mk`, `test_apache_rules_set_cleanup.py` sowie die neu erzeugten
Inventarbindungen und das Testarchiv.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `check-apache-rules-set-cleanup.sh`, Connector mit vollständiger Sperre | 0 | bestanden | Keine |
| dasselbe, Connector `304789c` | 1 | 22 verbotene Treffen gemeldet | Keine |
| dasselbe, Connector `5d669fe` ohne jede Sperre | 1 | 26 verbotene Treffen gemeldet | Keine |
| dasselbe, drei absichtlich veränderte Kopien | 1, 1, 2 | jeder Fehler gemeldet | Keine |
| `make check-apache-ruleset-cleanup-lint` ohne On-Demand-Auswahl | 0 | Harness ausgeführt und bestanden | Keine |
| `pytest test_apache_rules_set_cleanup.py` | 0 | 6 bestanden | Keine |
| `pytest tests/ci_security` | 0 | 466 bestanden | Keine |
| `pytest test_active_test_inventory.py` | 1 | 33 bestanden, 63 fehlgeschlagen; die Basis-Revision hat in dieser Umgebung dieselben Fehler | Keine |
| Werkzeuge für Inventarbindungen und Testarchiv mit `--check` | 0 | aktuell | Keine |

## Sicherheitsauswirkung

Im Framework wurde keine Sicherheitslücke behoben.

## Dokumentation und Runtime-Evidenz

Gepaarter Record und Index aktualisiert. Es wird keine Runtime-Evidenz beansprucht.

## Nicht ausgeführte Prüfungen

Kein kanonischer No-CRS- oder CRS-Lauf und kein vollständiges `make lint`: Keine
Capability und kein Laufzeitpfad ändert sich.

## Einschränkungen und Restrisiko

Der Test braucht einen Connector mit vollständiger Sperre. Die Connector-Änderung
muss vor dem Submodul-Update gemergt sein. Der Test prüft die Sperre des Connectors,
nicht die Bibliothek selbst.

## Finaler Diff- und Review-Status

Der Autor hat den finalen Diff, Leerraum und das Fehlen von Secrets geprüft.
Unabhängiges Review und CI stehen aus.
