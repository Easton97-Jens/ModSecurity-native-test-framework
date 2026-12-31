# Change Record: CR-20261231-optional-unused-product-code

**Sprache:** [English](CR-20261231-optional-unused-product-code.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-optional-unused-product-code |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `54b8b284833bef310a2f72bd9243bd0b9df5385d` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Mehrere Prüfungen verlangen Produktcode, den der Connector nie ausführt: einen abgeschalteten frühen Apache-Hook, einen vollständigen Request- und Response-Mapper für Apache und einen Anleitungsgenerator ohne Aufrufer. Solange die Prüfungen darauf bestehen, kann der Connector diesen Code nicht entfernen.

## Betroffene Komponenten und Sicherheitsgrenzen

Sechs On-Demand-Testmodule, ein C-Testprogramm und die Apache-Adoptionsprüfung. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

Die geänderten Module bestehen gegen den aktuellen Connector und gegen einen Connector ohne den unbenutzten Code. Die aktive Auswahl und ihre Grenzen ändern sich nicht.

## Untersuchte Alternativen

Die Tests zu löschen, würde Abdeckung für Connectoren verlieren, die den Code noch enthalten. Sie unverändert zu lassen, würde den Connector zwingen, toten Code zu behalten.

## Implementierungsentscheidung

Ein Connector enthält entweder den vollständigen geprüften Code oder nichts davon. Ist der Code vorhanden, laufen die bisherigen Prüfungen unverändert. Fehlt er, werden nur die Tests für diesen Code übersprungen. Das Apache-Testprogramm für Request-Ziel und annehmenden Socket ruft jetzt die Funktionen auf, die das Modul selbst benutzt, und hängt nicht mehr vom unbenutzten Mapper ab. Die Adoptionsprüfung verlangt neu, dass das Modul diese Werte an die Engine übergibt.

## Geänderte Dateien und Tests

- `apache_common_adoption_base.py`
- `apache_i12_mapper_probe.c`, `test_apache_i12_mapper.py`
- `test_apache_connection_phase_contract.py`, `test_apache_native_security_contract.py`
- `test_apache_common_adoption.py`: Der Fingerabdruck der geprüften Adoptionsprüfung ist für die oben genannte Änderung aktualisiert
- `test_connector_guides.py`, `test_native_host_fallback_contract.py`
- `test-selection-archive.generated.json`, mit dem zugehörigen Werkzeug neu erzeugt

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `python -m unittest` für die geänderten Module, aktueller Connector | 1 | alle bestehen bis auf die zwei bekannten Fehler in `test_connector_guides` | None |
| dieselben Module, Connector ohne den unbenutzten Code | 0 | bestanden; Tests für fehlenden Code übersprungen | None |
| `make -i quick-check` in einem Connector ohne den unbenutzten Code | 0 | keine fehlgeschlagene Prüfung | None |
| `update-inventory-bindings.py --check` | 0 | Bindungen bestätigt | None |
| `make check-documentation test-change-record-contract` | 0 | bestanden | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Die Prüfungen zu Verbindung, Headern und Fail-Closed-Verhalten für den aktiven Apache-Pfad bleiben in Kraft.

## Dokumentation und Runtime-Evidenz

Neu sind dieser paarige Record und sein Eintrag im Index. Es wurde keine Runtime-Evidenz erhoben.

## Nicht ausgeführte Prüfungen

Es wurde kein Host gestartet. `make lint` wurde hier nicht innerhalb von 280 Sekunden fertig; die CI des Pull Requests führt es aus. `build-migration-map.py --check` konnte in dieser Umgebung nicht laufen, weil es eine alte Connector-Revision braucht, die der Klon nicht enthält.

## Einschränkungen und Restrisiko

Zwei der drei Tests in `test_connector_guides.py` schlagen schon gegen den aktuellen Connector fehl: Sie erwarten 96 Anleitungen, der Generator liefert jetzt 64. Es sind On-Demand-Tests; sie entfallen, sobald der Connector den Generator entfernt.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
