# Change Record: CR-20270101-event-log-request-fields

**Sprache:** [English](CR-20270101-event-log-request-fields.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-event-log-request-fields |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `ef9bade602cf6522ca8cce93277b60ace71649cb` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Die vier Connectoren schreiben dasselbe JSONL-Ereignisprotokoll, aber nicht denselben Inhalt: NGINX und Apache lassen die Client-Adresse leer, HAProxy lässt zusätzlich Methode und Adresse der Anfrage leer. Der Connector füllt diese Felder demnächst. Mehrere Prüfungen vergleichen den Text der Schreibfunktionen oder übersetzen sie einzeln und würden den neuen Code ablehnen.

## Betroffene Komponenten und Sicherheitsgrenzen

Die NGINX-Adoptionsprüfung, die nativen HAProxy-Fixtures und ihre Tests. Reihenfolge und Fehlerbehandlung, die der NGINX-Schreiber einhalten muss, werden weiterhin genau verglichen.

## Akzeptanzkriterien

Dasselbe Framework besteht mit dem Connector vor und nach der Änderung. Mit dem neuen Connector beweisen die Tests die neuen Felder in der geschriebenen Zeile.

## Untersuchte Alternativen

Beliebigen Code zwischen den Schritten des Schreibers zuzulassen, würde nicht mehr beweisen, dass ein fehlgeschlagener Schritt das Schreiben verhindert.

## Implementierungsentscheidung

Der NGINX-Schreiber darf den Client-Schritt enthalten, aber nur vollständig: mit seinem Puffer und an seiner Stelle vor dem Serialisierer. Ohne den Puffer wird der Schritt abgelehnt und umgekehrt. Zwei Tests, die zwei Zeilen vergleichen, setzen jetzt einen festen Zeitstempel, weil der Serialisierer künftig den aktuellen ergänzt.

## Geänderte Dateien und Tests

- `check-nginx-common-adoption.py` und eine neue Mutation in `test_nginx_common_adoption.py`
- `test_nginx_bounded_event_uri.py`: neuer Test für eine normale, eine längste, eine zu lange und eine fehlende Client-Adresse
- `test_haproxy_native_physical_events.py`: Methode, Adresse ohne Query und Client-Adresse in jeder geschriebenen Zeile
- `native-cfamily-recipes.py`, `haproxy_i10_host_caller_test.c`, vier NGINX-Fixtures und zwei Ereignistests
- Das neu erzeugte Testarchiv und die Inventarbindungen

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| Neun geänderte Testmodule mit dem alten und dem neuen Connector | 1 | für beide gleich; acht bestehen, `test_native_result_event_protocol` hat die drei Fehler, die es vorher hatte (Quellen, die es nicht mehr gibt) | None |
| `check-nginx-common-adoption.py` mit dem alten und dem neuen Connector | 0 | bestanden | None |
| Vier Mutationstests des Schreibers aus `test_nginx_common_adoption` mit beiden Connectoren | 0 | bestanden | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Für den bestehenden Schreiber wird keine Prüfung schwächer.

## Dokumentation und Runtime-Evidenz

Außer diesem Record ändert sich keine Dokumentation. Es wurde keine kanonische Evidenz erzeugt.

## Nicht ausgeführte Prüfungen

Kein Live-Lauf mit einem Webserver. Die übrigen Tests von `test_nginx_common_adoption` liefen nicht lokal.

## Einschränkungen und Restrisiko

Beide Formen des Schreibers werden angenommen, bis die Connector-Änderung gemergt ist.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Whitespace und das Fehlen von Secrets geprüft. Owner-Review und CI werden im Pull Request festgehalten. Der Parent-Gitlink ist unverändert; MRTS ist nicht berührt.
