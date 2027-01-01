# Change Record: CR-20261231-drop-unused-common-checks

**Sprache:** [English](CR-20261231-drop-unused-common-checks.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-drop-unused-common-checks |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `1647aa99e06cfdcc401f47fde23a535eb7e9eae6` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Der gemeinsame Code des Connectors unter `common/` darf nur Code enthalten, den die Connectoren benutzen. Mehrere Prüfungen verlangen gemeinsame Funktionen, Header und C++-Hüllen, die kein Connector aufruft. Solange die Prüfungen darauf bestehen, kann der Connector sie nicht entfernen.

## Betroffene Komponenten und Sicherheitsgrenzen

Vertrags- und Kurzprüfungen für Common, das Fuzz-Programm für Header, ein aktiver Header-Fall, C-Testprogramme und die Quelllisten der C-Standard-Prüfungen. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

Die geänderten Prüfungen bestehen gegen den aktuellen Connector und gegen einen Connector ohne die unbenutzten Funktionen, bis auf den unter Einschränkungen genannten Listenvergleich. Anzahl, Kennungen und Grenzen der aktiven Fälle ändern sich nicht.

## Untersuchte Alternativen

Jede entfernte Funktion optional zu machen, würde Tests für Code behalten, den kein Host ausführt. Die Prüfungen zu behalten, würde den Connector zwingen, unbenutzten Code mitzuführen.

## Implementierungsentscheidung

Anforderungen an Funktionen ohne Aufrufer im Produkt entfallen. Tests, die aktives Verhalten über eine solche Funktion erreichten, rufen jetzt direkt die aktive Funktion auf:

- Die Ereignisausgabe wird über `msconnector_event_write_json_ex` geprüft, der Integritäts-Hash über `msconnector_integrity_event_hash`.
- Das Fuzz-Programm für Header und der aktive Header-Fall prüfen die Ressourcengrenzen, die die Connectoren auf Request-Header anwenden. Die drei Fallkennungen bleiben gleich. Der zuvor geprüfte strenge Parser für `Content-Length` hat keinen Aufrufer im Produkt.
- Connector-Profile werden mit `msconnector_profile_registry_find` gesucht.

## Geänderte Dateien und Tests

- `check-common-helpers.sh`, `check-common-sdk-contract.py`, `check-adapter-contracts.py`, `check-common-flow-integrity.py`, `check-common-memory-safety.sh`, `check-adapter-helpers.sh` und die Kopien im Katalog
- `common_http_headers_fuzz.c`, `check-common-http-header-fuzz.sh`
- `active_header_case.c`, `run-active-header-case.sh`, `active-cases.json`
- `event_json_query_redaction_test.c`, `event_json_utf8_smoke.c`, `test_resource_limits_hard_caps.c`, `transaction_phase_contract_test.c`, `transaction_runtime_events_test.c`
- `test_pr382_decision_safety.py`, `test_sonar_reliability_contract.py`
- `connector_action_pins.py`, `test_connector_action_pins.py`: geprüfte Ergänzung für die Aktion der Common-Struktur, gebunden an deren genaue neue Bytes
- C-Standard-Prüfungen für Apache, HAProxy und NGINX, `adapter_metadata.py`, `write_smoke_result.py`, die Aktion für die Common-Struktur
- `test-selection-archive.generated.json` und die Inventar-Bindungen, mit den zugehörigen Werkzeugen neu erzeugt

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| Prüfungen für Common-Helfer, SDK-Vertrag, Adapter-Vertrag, Ablauf-Integrität, Speichersicherheit und Adapter-Helfer, aktueller Connector | 0 | bestanden | None |
| dieselben Prüfungen, Connector ohne die unbenutzten Funktionen | 0 | bestanden | None |
| die drei aktiven Header-Fälle, beide Connectoren | 0 | bestanden | None |
| Fuzz-Programm für Header, 60.000 zufällige Eingaben mit AddressSanitizer und UndefinedBehaviorSanitizer, beide Connectoren | 0 | kein Befund | None |
| `python -m unittest`, 160 Testmodule, Connector ohne die unbenutzten Funktionen | 1 | 126 Module bestehen; dieselben Fehlschläge wie das unveränderte Framework mit dem aktuellen Connector | None |
| dieselben Module, aktueller Connector | 1 | ein zusätzlicher Fehlschlag in `test_c_cpp_diagnostics`, siehe Einschränkungen | None |
| die 24 Ziele von `make lint`, einzeln ausgeführt | 1 | 23 bestehen; zwei Tests in `test-live-matrix-contract` schlagen hier mit und ohne diese Änderung fehl | None |
| `make check-documentation test-change-record-contract` | 0 | bestanden | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Die Prüfungen des aktiven Codes zu Schwärzung, Ressourcengrenzen, Header-Validierung und Ereignisgröße bleiben in Kraft.

## Dokumentation und Runtime-Evidenz

Neu sind dieser paarige Record und sein Eintrag im Index. Es wurde keine Runtime-Evidenz erhoben.

## Nicht ausgeführte Prüfungen

Es wurde kein Host gestartet. Die libFuzzer-Laufzeit ist hier nicht installiert, deshalb lief das Fuzz-Programm mit zufälligen Eingaben. Die C-Standard-Prüfungen für HAProxy und NGINX brauchen Host-Header, die hier fehlen; die CI des Pull Requests führt aus, was sie bereitstellt.

## Einschränkungen und Restrisiko

Der On-Demand-Test, der die NGINX-Bauliste mit der Liste der C-Standard-Prüfung vergleicht, schlägt gegen den aktuellen Connector fehl, weil dessen NGINX-Bau noch `redaction.c` und `crs.c` nennt. Er besteht, sobald der Connector die beiden Dateien entfernt.

`migration-baseline.json` und `test-map.tsv` beschreiben die historische Herkunft des Header-Falls und behalten seinen alten Zwecktext. Die Abdeckung der entfernten Funktionen endet mit dieser Änderung; auf einen Host wirkt das nicht, weil kein Host sie aufruft.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
