# Change Record: CR-20270101-shared-framework-context-action

**Sprache:** [English](CR-20270101-shared-framework-context-action.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-shared-framework-context-action |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `b08942b923e8cee847b7fe65781343cfadc1e8b8` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Sechzehn Jobs des Connectors wiederholen dieselben drei Schritte: Framework-Gitlink lesen, Python-Interpreter prüfen, Testkontext binden. Der Connector legt sie in einer eigenen Composite Action zusammen. Die Prüfungen des Frameworks lesen den Workflow-Text und würden diese Schritte nicht mehr sehen.

## Betroffene Komponenten und Sicherheitsgrenzen

Der Workflow-Leser, der Workflow-Linter und die Prüfung vorgeschlagener Werkzeug-Updates. Rechte, Zugangsdaten und Action-Pins sind unverändert.

## Akzeptanzkriterien

Die Prüfungen liefern für den heutigen Connector und für den Connector mit der gemeinsamen Action dieselben Ergebnisse.

## Untersuchte Alternativen

Eine Action im Framework brächte eine weitere festgelegte Revision in jeden Job. Gelockerte Prüfungen würden die Schritte verbergen.

## Implementierungsentscheidung

Der Leser ersetzt einen Aufruf von `$/.github/actions/framework-context` durch die Schritte dieser Action. So sieht jede Prüfung weiterhin, was der Job ausführt. Er akzeptiert nur diesen Pfad und die exakte Bindung des Interpreters. Eine Bedingung, eine Umgebung, eine Fehlerausnahme oder eine verschachtelte Action wird abgelehnt.

Der Linter gibt Composite Actions des Connectors an actionlint und ShellCheck. Die Prüfung der Werkzeug-Updates kopiert die Action, sobald der Connector sie hat.

## Geänderte Dateien und Tests

- `workflow_sources.py`, `lint_workflows.py`, `workflow_update_validation.py`
- `test_workflow_sources.py`, `test_lint_workflows.py`
- `active-cases.json`, `test-selection-archive.generated.json`, mit ihren Werkzeugen neu erzeugt

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `test_workflow_sources` (31 Tests) | 0 | bestanden | None |
| `test_lint_workflows` (12 Tests) | 0 | bestanden | None |
| 16 Workflow-Testmodule mit dem heutigen Connector, vorher und nachher | gemischt | gleiche Ergebnisse; Module mit Fehlern schlugen schon vorher fehl | None |
| dieselben 16 Module mit der gemeinsamen Action im Connector | gemischt | dieselben Tests bestehen | None |
| Aktive Gruppen `supply-chain` und `inventory`, beide Connector-Stände | 0 | bestanden | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Der geschlossene Aufrufvertrag hält die Schritte für alle Prüfungen sichtbar.

## Dokumentation und Runtime-Evidenz

Neu sind dieser paarige Record und sein Eintrag im Index. Es wurde keine Runtime-Evidenz erhoben.

## Nicht ausgeführte Prüfungen

Lokal lief Python 3.15.0b4, nicht die festgelegte Patch-Version. Die CI benutzt die festgelegte.

## Einschränkungen und Restrisiko

Keine bekannt.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
