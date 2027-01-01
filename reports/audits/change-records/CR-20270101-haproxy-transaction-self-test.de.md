# Change Record: CR-20270101-haproxy-transaction-self-test

**Sprache:** [English](CR-20270101-haproxy-transaction-self-test.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-haproxy-transaction-self-test |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `bc440226dd3f50445ea0ca95ce5b41610f588fd4` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Das HAProxy-Binding enthält noch Einzelaufrufe des früheren SPOP-Agenten. Der HTX-Filter benutzt sie nicht, die Selbsttests des Frameworks aber schon. Der Connector kann sie erst entfernen, wenn dasselbe Verhalten über die HTX-Schnittstelle getestet wird.

## Betroffene Komponenten und Sicherheitsgrenzen

Der Selbsttest des HAProxy-Bindings, ein Test mit Engine-Attrappe und acht Quelltextverträge. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

Blockieren in Phase 1 und 2, die Grenze für Request-Bodys, die CRS-Probe, Fehlerbehandlung und Aufräumreihenfolge werden über die Transaktionsschnittstelle geprüft, die der HTX-Filter benutzt. Die Tests bestehen mit und ohne die SPOP-Einzelaufrufe im Connector.

## Untersuchte Alternativen

Die alten Tests zu behalten, würde Produktcode am Leben halten, den kein Host ausführt. Sie ersatzlos zu löschen, würde die Prüfungen für Aufräumreihenfolge und Fehlerbehandlung verlieren.

## Implementierungsentscheidung

Der Selbsttest legt eine Engine aus einer Regeldatei an, beginnt eine Transaktion mit dem HTX-Profil, übergibt den Body, schließt den Request ab und beendet die Transaktion. Er prüft jetzt auch einen erlaubten Request in Phase 1.

Der Test mit Engine-Attrappe übersetzt Binding, Mapper und Common-Code des Produkts unverändert und ersetzt nur die native Engine-Schnittstelle. Er deckt alle vier Phasen ab, den Ausfall jedes nativen Aufrufs und das Blockieren in jeder Phase. Die zwei aktiven Fälle behalten ihre Kennungen.

## Geänderte Dateien und Tests

- `haproxy_modsecurity_binding.inc`, `haproxy_modsecurity_binding_self_test.c`
- `test_haproxy_binding_refactor.py`
- `test_haproxy_native_http_version.py`, `test_haproxy_native_phase4_observations.py`
- `test_haproxy_binding_phase_contract.py`, `test_haproxy_header_validation_contract.py`, `test_haproxy_transaction_contract_binding.py`, `test_native_api_fail_closed_contract.py`, `test_native_host_fallback_contract.py`, `test_native_result_event_protocol.py`, `check-haproxy-htx-overlay.py`
- `test-selection-archive.generated.json` und die Inventar-Bindungen, mit den zugehörigen Werkzeugen neu erzeugt

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `connector_native_tests/run.py` mit `--self-test`, Connector mit und ohne die SPOP-Einzelaufrufe | 0 | bestanden | None |
| dasselbe mit `--self-test-crs` und einer kleinen SQL-Injection-Regel, Connector ohne die Einzelaufrufe | 0 | bestanden; ohne passende Regel schlägt der Test wie vorgesehen fehl | None |
| 40 Module für HAProxy und native Verträge, Connector mit und ohne die Einzelaufrufe | 1 | dieselben Fehlschläge wie vor dieser Änderung, kein neuer | None |
| `make check-documentation test-change-record-contract` | 0 | bestanden | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Die Prüfungen zu Fail-Closed-Verhalten, Endpunktprüfung und Request-Grenzen decken jetzt den Weg ab, den HAProxy ausführt.

## Dokumentation und Runtime-Evidenz

Neu sind dieser paarige Record und sein Eintrag im Index. Es wurde keine Runtime-Evidenz erhoben.

## Nicht ausgeführte Prüfungen

Es wurde kein HAProxy gestartet. Die CRS-Probe lief mit einer kleinen lokalen Regel, weil das CRS hier nicht verfügbar ist.

## Einschränkungen und Restrisiko

Ein Test entfällt: Er prüfte nur, dass der entfernte CRS-Einzelaufruf einen fehlenden Host ablehnt. Der Mapper-Test für einen fehlenden Host-Header bleibt. Tests für den SPOP-Agenten selbst schlagen wie bisher fehl, weil es den Agenten nicht mehr gibt; sie können getrennt gelöscht werden.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
