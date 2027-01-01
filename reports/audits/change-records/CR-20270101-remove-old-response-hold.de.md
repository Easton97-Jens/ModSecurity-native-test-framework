# Change Record: CR-20270101-remove-old-response-hold

**Sprache:** [English](CR-20270101-remove-old-response-hold.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-remove-old-response-hold |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `ae873730d90e5af18bea497f4250984a1e33e4d7` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Kein Connector hält noch eine Antwort für Phase 4 zurück. Die Prüfungen und Tests enthielten weiter die Verträge für das frühere Zurückhalten, damit sie mit beiden Ständen des Connectors laufen konnten. Auch die Modusproben des HAProxy-Harness erwarteten noch, dass eine kleine Antwort vor dem Ergebnis von Phase 4 nicht gesendet ist. Die geplante No-CRS-Baseline schlug deshalb bei HAProxy fehl, obwohl der Connector richtig arbeitet.

## Betroffene Komponenten und Sicherheitsgrenzen

Die Common-Adoption-Prüfungen für NGINX und Apache, der Generator der Konfigurationsreferenz, die HAProxy-Modusproben, die Rezepte der nativen C-Analyse und Testmodule mit ihren Fixtures. Keine Sicherheitsgrenze ändert sich.

## Akzeptanzkriterien

Die Prüfungen und Tests bestehen mit dem aktuellen Connector. Die NGINX-Prüfung weist einen Connector ab, der wieder Header oder Bodydaten zurückhält, und einen, der die Header nach einer erlaubenden Entscheidung nicht mehr weiterleitet.

## Untersuchte Alternativen

Beide Verträge zu behalten würde einem Connector die Rückkehr zum Zurückhalten erlauben, ohne dass eine Prüfung fehlschlägt.

## Implementierungsentscheidung

Die Zweige für das Zurückhalten, die Freigabe zurückgehaltener Daten und die eigene Streaming-Direktive sind entfernt. Der Vertrag für direktes Streaming bleibt und verlangt jetzt auch, dass erlaubte Response-Header sofort an den nächsten Filter gehen. Zwei neue Mutationen belegen das. Der Fingerabdruck der Apache-Prüfung ist erneuert. Die HAProxy-Modusproben verlangen jetzt bei jeder Antwort, dass sie beim Ergebnis von Phase 4 schon gesendet ist.

## Geänderte Dateien und Tests

- `check-nginx-common-adoption.py`, `apache_common_adoption_base.py`, `connector_config_reference.py`, `native-cfamily-recipes.py`
- `test_nginx_common_adoption.py` und die anderen NGINX-Module für Phase 4, `test_apache_common_adoption.py`, `test_connector_config_reference.py`
- `haproxy_htx_smoke_helper.py` und sein Testmodul
- Fixtures für HAProxy und lighttpd, `c_source_contract.py` und das neu erzeugte Archiv

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| 40 Lint-Ziele des Connectors, Connector-master `2c56844` mit diesem Framework | 0 | bestanden | None |
| 24 Lint-Ziele des Frameworks | 1 | 23 bestehen; zwei Tests von `test-live-matrix-contract` können in diesem Container nicht laufen | None |
| `test_nginx_common_adoption` (130 Tests) | 0 | bestanden | None |
| 12 weitere geänderte Testmodule und die HAProxy-Helfertests (40) | 0 | bestanden | None |
| No-CRS-Baseline für HAProxy 3.2.28, vor der Änderung | 1 | fünf Modusproben scheitern an der bereits gesendeten Antwort | None |
| dieselbe mit dieser Änderung und libModSecurity 3.0.19 | 0 | bestanden, alle fünf Modusproben | None |

## Sicherheitsauswirkung

Es wurde keine Security-Remediation durchgeführt. Die Prüfungen, dass Engine-Fehler und natives Reject fail-closed enden, bleiben.

## Dokumentation und Runtime-Evidenz

Der Text der erzeugten Konfigurationsreferenz ändert sich nicht. Es wurde keine kanonische Evidenz erzeugt.

## Nicht ausgeführte Prüfungen

HTTP/2 und HTTP/3 liefen nicht live, und für Apache, NGINX und lighttpd gab es keinen Live-Lauf.

## Einschränkungen und Restrisiko

Kommentare in drei Harnessen erklären Größen noch mit dem früheren Zurückhalten; die Größen bleiben gültig.

## Finaler Diff- und Review-Status

Der Autor hat Diff, Leerraum und Freiheit von Secrets geprüft. Owner-Review und CI stehen im Pull Request. Der Parent-Gitlink ist unverändert, MRTS ist unberührt.
