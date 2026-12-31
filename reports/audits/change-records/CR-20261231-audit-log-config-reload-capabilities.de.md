# Change Record: CR-20261231-audit-log-config-reload-capabilities

**Sprache:** [English](CR-20261231-audit-log-config-reload-capabilities.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-audit-log-config-reload-capabilities |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `54b8b284833bef310a2f72bd9243bd0b9df5385d` |
| Issue oder Pull Request | Bei Erstellung des Records keiner |

## Motivation und Problemstellung

Die Connectoren schreiben Audit-Logs und nehmen Reloads an, aber das
Capability-Manifest hat dafür keine Namen. Die TODO-Listen der Connectoren
verlangen beides.

## Betroffene Komponenten und Sicherheitsgrenzen

Manifest-Schema, No-CRS-Katalog und dessen Prüfung, Capability-Collector,
generierter Vertragskatalog und ein neuer Runner. Keine Sicherheitsgrenze
ändert sich.

## Akzeptanzkriterien

- Die Prüfung akzeptiert `audit_log` und `config_reload`.
- Zu jedem Namen gibt es einen Katalogfall.
- Ein Connector, der sie noch nicht deklariert, besteht weiterhin und führt
  keinen der Fälle aus.
- Unbekannte Namen werden weiterhin abgelehnt.

## Untersuchte Alternativen

Beide Namen sofort zu verlangen wurde verworfen. Das Submodul-Update im Parent
würde fehlschlagen, weil der Parent die Namen erst danach deklariert.

## Implementierungsentscheidung

Beide Namen gelten als Übergang: Eine fehlende Deklaration zählt als
`not_implemented` und kann daher nie einen Fall auswählen. Alle anderen Namen
bleiben Pflicht. Der Reload-Runner sendet Anfragen, führt einen übergebenen
Reload-Befehl aus und schlägt bei jeder fehlgeschlagenen Anfrage fehl oder wenn
die geänderte Regel nicht aktiv wird. NGINX gehört nicht zum Reload-Fall, weil
sein geschlossener Executor-Vertrag keine Reload-Operation hat.

## Geänderte Dateien und Tests

Geändert: `no_crs_baseline.py`, `connector_capabilities.py`, Manifest-Schema,
`catalog.json`, generierter Vertragskatalog, regenerierte Inventarbindungen samt Testarchiv und
zwei Zählprüfungen. Neu:
`audit_log_contains_rule_id.yaml`, `config_reload_under_traffic.py` und
`test_audit_log_config_reload_capabilities.py` mit positiven, fehlenden,
unbekannten und fehlschlagenden Fällen.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `make check-no-crs-catalog` | 0 | PASS, 171 Fälle | Keine |
| `python ci/tools/generate-framework-contract-catalog.py --check` | 0 | generierter Katalog ist aktuell | Keine |
| `connector_capabilities.py check`, Parent ohne und mit den Deklarationen | 0 | 4 Connectoren, 62 Capabilities, beide Male | Keine |
| `pytest tests/contract_api tests/no_crs/test_audit_log_config_reload_capabilities.py` | 0 | 40 bestanden | Keine |
| `pytest tests/no_crs` | 1 | 555 bestanden, 85 fehlgeschlagen; die Basisrevision hat in dieser Umgebung dieselben 85 Fehler | Keine |
| `pytest tests/security_regression`, je Datei | 1 | kein Fehler, den die Basisrevision nicht hat | Keine |
| Vier Dokumentationsprüfungen und die Coverage-Summary-Prüfung aus `make check-documentation` | 0 | bestanden | Keine |
| `ruff check` für die geänderten Python-Dateien | 0 | bestanden | Keine |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt.

## Dokumentation und Runtime-Evidenz

Dieser gepaarte Record. Lokale Live-Tests am 31.12.2026 mit libModSecurity 3.0.18, je ein Host auf
Loopback. Sie sind keine kanonische Evidence und haben keine Run-ID.

| Host | Audit-Eintrag mit Regel-ID 1100001 nach einem `403` | Ein Reload mit 4 Workern | Wiederholte Reloads |
| --- | --- | --- | --- |
| Apache 2.4.72, Regeln auf Serverebene | vorhanden | 0 fehlgeschlagene Anfragen, 3 von 3 Läufen | 60 Reloads, 0 von 75819 Anfragen fehlgeschlagen |
| NGINX 1.31.11 | vorhanden | 0 fehlgeschlagene Anfragen | 20 Reloads, 0 von 166828 Anfragen fehlgeschlagen |
| HAProxy 3.2.28 | vorhanden | 0 fehlgeschlagene Anfragen | 20 Reloads, 0 von 29308 Anfragen fehlgeschlagen |
| lighttpd 1.4.85 mit den Connector-Patches | vorhanden | 0 fehlgeschlagene Anfragen | 20 Reloads, 0 von 56853 Anfragen fehlgeschlagen |

## Nicht ausgeführte Prüfungen

Kein kanonischer No-CRS-Lauf und kein CRS-Lauf: Keine Capability wird
hochgestuft. `make lint` stoppt lokal in `test-live-matrix-contract` mit zwei
Fehlern. Die Basisrevision hat in dieser Umgebung dieselben zwei.

## Einschränkungen und Restrisiko

Das Apache-Ergebnis gilt nur für Regeln auf Serverebene. Über andere Konfigurationsebenen trifft es keine Aussage.
Der Reload-Fall hat keinen kanonischen Executor. Die Übergangsregel kann
entfallen, sobald der Parent beide Namen deklariert.

## Finaler Diff- und Review-Status

Der Autor hat den finalen Diff, Whitespace und das Fehlen von Secrets geprüft.
Unabhängiges Review und CI stehen aus.
