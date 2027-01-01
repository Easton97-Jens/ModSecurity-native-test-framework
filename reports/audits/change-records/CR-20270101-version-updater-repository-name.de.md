# Change Record: CR-20270101-version-updater-repository-name

**Sprache:** [English](CR-20270101-version-updater-repository-name.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-version-updater-repository-name |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `bc440226dd3f50445ea0ca95ce5b41610f588fd4` |
| Issue oder Pull Request | Bei Erstellung des Records keiner |

## Motivation und Problemstellung

Die Publish-Jobs von `check-common-versions.yml` und `check-python-version.yml`
verlangten noch den früheren Namen `Easton97-Jens/ModSecurity-test-Framework`. Im
aktuellen Repository wurden sie übersprungen, daher konnte kein Update-Pull-Request
entstehen.

## Betroffene Komponenten und Sicherheitsgrenzen

Die Repository-Bedingung beider Publish-Jobs und der Vertragsprüfer, der sie verlangt.
Die Bedingung ist Teil der Vertrauensprüfung von Jobs, die mit einem App-Token
schreiben können.

## Akzeptanzkriterien

- Beide Bedingungen nennen genau `Easton97-Jens/ModSecurity-native-test-framework`.
- Der Prüfer lehnt den früheren Namen ab.

## Untersuchte Alternativen

Beide Namen zu akzeptieren wurde verworfen, weil es die Vertrauensgrenze erweitert.

## Implementierungsentscheidung

Nur der Name ändert sich. Auslöser, Branch-Bedingung, Berechtigungen und Schritte
bleiben gleich. Die Jobs pushen auf einen festen Wartungs-Branch und öffnen oder
aktualisieren einen Draft-Pull-Request. Sie mergen nicht.

## Geänderte Dateien und Tests

Zwei Workflows, `check-ci-security-contract.py`, `test_updater_readiness.py` sowie die
neu erzeugten Inventarbindungen und das Testarchiv.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `unittest discover` für `tests/ci_security` | 0 | 473 bestanden | Keine |
| `check-ci-security-contract.py`, `check-github-actions-workflows.py`, `check-workflow-action-pins.py` | 0 | bestanden | Keine |
| `make check-documentation`, Werkzeuge für Inventarbindungen und Testarchiv mit `--check` | 0 | bestanden | Keine |

## Sicherheitsauswirkung

Die Publish-Jobs können auf dem vertrauenswürdigen `master` wieder laufen, nach Zeitplan
oder nach einem manuellen Start. Ihre übrigen Bedingungen sind unverändert.

## Dokumentation und Runtime-Evidenz

Gepaarter Record und Index aktualisiert. Es wird keine Runtime-Evidenz beansprucht.

## Nicht ausgeführte Prüfungen

Keiner der beiden Workflows wurde gestartet.

## Einschränkungen und Restrisiko

Die Jobs brauchen die GitHub App und ihre Konfiguration
(`WORKFLOW_UPDATER_APP_CLIENT_ID`, `WORKFLOW_UPDATER_APP_PRIVATE_KEY`) im aktuellen
Repository. Ob sie gesetzt sind, wurde nicht geprüft. Fehlen sie, bricht der
Publish-Job mit einer klaren Meldung ab.

## Finaler Diff- und Review-Status

Der Autor hat den finalen Diff, Leerraum und das Fehlen von Secrets geprüft.
Unabhängiges Review und CI stehen aus.
