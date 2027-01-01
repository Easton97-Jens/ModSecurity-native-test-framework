# Change Record: CR-20270101-phase4-without-response-hold

**Sprache:** [English](CR-20270101-phase4-without-response-hold.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-phase4-without-response-hold |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `b87b82590c211a27fc6f63ca81d3256a8d1db0ef` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Apache, HAProxy und lighttpd halten demnächst keine Antworten bis 64 KiB mehr für Phase 4 zurück. Viele Tests und der Held-Response-Runner erwarten das Zurückhalten. Der Connector kann sich deshalb erst nach dem Framework ändern.

## Betroffene Komponenten und Sicherheitsgrenzen

Der native Late-Response-Runner, die Lifecycle-Matrix, die Harnesse für Apache, HAProxy und lighttpd, ihre Quelltextverträge und der Generator der Konfigurationsreferenz. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

Die Lint-Ziele des Connectors bestehen mit dem Connector vor und nach seiner Änderung. Der Runner belegt für Safe, Strict und Off, dass der erste Teil einer Antwort vor ihrem Ende ankommt, was der Client nach einem späten Treffer sieht und dass andere Streams weiterlaufen.

## Untersuchte Alternativen

Beide Repositories im selben Moment zu ändern ist nicht möglich, weil der Connector das Framework über eine Revision festlegt. Prüfungen, die in der CI des Connectors laufen, akzeptieren deshalb beide Stände.

## Implementierungsentscheidung

Aus dem Held-Response-Runner wird der Late-Response-Runner. Sein Backend sendet den ersten Teil, wartet, bis der Client ihn hat, und sendet dann die Markierung. Strict und Off müssen eine HTTP/1-Verbindung schließen und nur den betroffenen HTTP/2-Stream zurücksetzen; Safe muss alles ausliefern und protokollieren.

Prüfungen und erzeugte Texte suchen den Header `response_hold.h` des Connectors und wählen den passenden Vertrag. Harness-Modi, die nur das Zurückhalten geprüft haben, entfallen: `precommit_deny` und `engine_append_failure` des Apache-Smoke.

## Geänderte Dateien und Tests

- `tests/runners/native_late_response_run.py`, `native_late_wire.py`, `test_native_late_response.py` ersetzen die Held-Response-Dateien; `live_matrix.py`
- Harnesse für Apache, HAProxy und lighttpd unter `connector_suite/adapters`
- `apache_common_adoption_base.py`, `connector_config_reference.py`, `apache_off_proof.py`
- Testmodule für Phase 4 unter `connector_suite/modsecurity_connector_tests`
- `active-cases.json` mit derselben Anzahl an Fällen und das neu erzeugte Archiv
- Connector-Testguide, Lifecycle-Matrix und Protokollvorbereitung, Englisch und Deutsch

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| 40 Lint-Ziele des Connectors, Connector mit und ohne Zurückhalten | 0 | bestanden | None |
| 215 Testmodule mit dem Connector ohne Zurückhalten | 1 | kein Fehlschlag, den das frühere Framework nicht auch hatte | None |
| dasselbe mit dem Connector, der noch zurückhält | 1 | neun On-Demand-Module verlangen das neue Verhalten | None |
| Late-Response-Runner mit Apache 2.4.58 und HAProxy | 0 | je 9 von 9 Kontrollen | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Die Prüfungen, dass Engine-Fehler und natives Reject in jedem Modus fail-closed enden, bleiben.

## Dokumentation und Runtime-Evidenz

Die Anleitungen sind in beiden Sprachen angepasst. Die Live-Läufe sind lokale Kontrollen, keine kanonische Evidenz.

## Nicht ausgeführte Prüfungen

Der Late-Response-Runner lief nicht mit NGINX, weil hier kein passender Build vorliegt. HTTP/3 lief nicht.

## Einschränkungen und Restrisiko

Die Zweige für einen Connector, der Antworten zurückhält, können weg, sobald der Connector geändert ist.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
