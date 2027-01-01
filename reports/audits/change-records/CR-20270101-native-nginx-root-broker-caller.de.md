# Change Record: CR-20270101-native-nginx-root-broker-caller

**Sprache:** [English](CR-20270101-native-nginx-root-broker-caller.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-native-nginx-root-broker-caller |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `dcc62efb5015d3d38032e925068a5f6e6445b3a2` |
| Issue oder Pull Request | Pull Request dieses Branches |

## Motivation und Problemstellung

Der Caller des geschützten NGINX-Root-Workflows pinnt noch ein Commit-Paar der
abgelösten Repositorys, deshalb startet der Workflow nicht. Der Root-Job für das
aktuelle Repository ist gemergt, und der Connector-`master` wählt ihn aus.

## Betroffene Komponenten und Sicherheitsgrenzen

Die geprüfte Caller-Quelle und ihre Projektion in den Connector. Der Caller
entscheidet, welcher Code den Root-Job erreicht.

## Akzeptanzkriterien

- Der Caller pinnt einen Connector-Commit und einen Framework-Commit, beide auf
  `master`.
- Der Connector-Commit wählt genau diesen Framework-Commit aus.
- Keine Caller-Quelle verweist auf die abgelösten Repositorys.

## Untersuchte Alternativen

Branch-Namen zu pinnen wurde verworfen, weil Root nur geprüften, gepinnten Code
ausführen darf.

## Implementierungsentscheidung

Der Caller pinnt Connector `1651a59a82f08d76aafc8e818828b052dab2485c` und Framework
`dcc62efb5015d3d38032e925068a5f6e6445b3a2`. Der Digest der Caller-Quelle ist
entsprechend aktualisiert. Aufbau, Rechte und Auslöser des Callers bleiben gleich.

## Geänderte Dateien und Tests

- Die Caller-Quelle `connector-protected-nginx-root-broker-caller.yml` und ihre
  Verträge in `protected_nginx_caller.py`, `protected_nginx_broker_caller.py`,
  `check-python-version-contract.py` und `connector_action_pins.py`.
- Tests dieser Dateien, das aktive Testinventar und das erzeugte Testarchiv.
- `docs/testing/protected-nginx-caller-projection.de.md` und das englische
  Gegenstück.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder freigegebener Evidenzpfad |
| --- | --- | --- | --- |
| Tests zu Caller, Projektion und Action-Pins | 0 | PASS | Lokaler Lauf, nicht aufbewahrt |

## Sicherheitsauswirkung

Der Caller wählt geprüften Code der aktuellen Repositorys über vollständige
Commit-IDs. Er akzeptiert weiterhin nur einen manuellen Start auf dem geschützten
`master` und gibt keine Secrets weiter.

## Dokumentation und Runtime-Evidenz

Das oben genannte Dokument nennt das neue Paar. Gehostete Evidenz gibt es noch nicht.

## Nicht ausgeführte Prüfungen

Der gehostete Workflow läuft erst, wenn der Connector diesen Caller projiziert hat.

## Einschränkungen und Restrisiko

Der Connector muss diesen Caller in einer geprüften Änderung übernehmen, weil sein
automatisches Submodul-Update bei einem geänderten geschützten Vertrag anhält.
Spätere Änderungen am Root-Job brauchen dieselben zwei Schritte.

## Finaler Diff- und Review-Status

Der Diff enthält nur die oben genannten Dateien und die Record-Indizes. Keine Secrets
und keine Submodul-Änderungen.
