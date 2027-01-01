# Change Record: CR-20270101-unused-common-code-checks

**Sprache:** [English](CR-20270101-unused-common-code-checks.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-unused-common-code-checks |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `7e649ea45011e6441b49b3ca9bc1481618e507ed` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Der Connector entfernt demnächst Common-Code, den kein Connector benutzt. Das automatische Framework-Update des Connectors ist gescheitert, weil die C17-Quelltextliste für NGINX zwei Dateien nicht mehr nannte, die der Connector noch übersetzt. Zwei weitere Prüfungen würden umgekehrt scheitern, sobald der Connector den ungenutzten Code entfernt.

## Betroffene Komponenten und Sicherheitsgrenzen

Die C17-Quelltextliste für NGINX und ihr Vergleich, das aktive Testinventar und der Common-Sicherheitsvertrag. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

Alle Lint-Ziele des Connectors bestehen mit diesem Framework, sowohl mit dem heutigen Connector als auch mit dem Connector ohne den ungenutzten Code.

## Untersuchte Alternativen

Beide Repositories im selben Moment zu ändern ist nicht möglich, weil der Connector das Framework über eine Revision festlegt.

## Implementierungsentscheidung

Das C17-Skript nimmt `redaction.c` und `crs.c` nur auf, solange die Konfiguration des NGINX-Moduls sie nennt. Der Vergleich mit dieser Konfiguration bleibt für jede andere Datei exakt.

Das Inventar hält vier Header nicht mehr fest, die nur ungenutzter Code braucht. Fälle, Gruppen und Kennungen sind unverändert.

Der Common-Sicherheitsvertrag verlangte das Wort `non_crypto` irgendwo in der Integrity-API. Er verlangt es jetzt im Namen jeder öffentlichen Hash-Hilfsfunktion, dazu den Satz, dass die Hashes Ereignisse nicht authentifizieren.

## Geänderte Dateien und Tests

- `check-nginx-c-standards.sh`, `check-nginx-c-standard-wiring.py`
- `check-common-security-contract.py`
- `active-cases.json`; `test-selection-archive.generated.json`, mit dem zugehörigen Werkzeug neu erzeugt

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| 40 Lint-Ziele des Connectors, Connector-master `d2819e41` | 0 | bestanden | None |
| dasselbe mit dem Connector ohne den ungenutzten Common-Code | 0 | bestanden | None |
| `make quick-check` im Connector, beide Stände | 0 | bestanden | None |
| Common-Sicherheitsvertrag mit falsch benannter Hash-Hilfsfunktion und ohne den Satz | 1 | schlägt wie vorgesehen fehl | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Die Namensregel für Hash-Hilfsfunktionen ist strenger als vorher.

## Dokumentation und Runtime-Evidenz

Neu sind dieser paarige Record und sein Eintrag im Index. Es wurde keine Runtime-Evidenz erhoben.

## Nicht ausgeführte Prüfungen

Die C17-Syntaxprüfung der NGINX- und HAProxy-Quellen lief lokal nicht, weil die Host-Header hier fehlen. Sie läuft in der CI.

## Einschränkungen und Restrisiko

Die Ausnahme für die zwei Quelldateien kann weg, sobald der Connector sie entfernt hat.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
