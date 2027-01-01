# Change Record: CR-20270101-libmodsecurity-3-0-19

**Sprache:** [English](CR-20270101-libmodsecurity-3-0-19.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-libmodsecurity-3-0-19 |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `02376bffaa025b4913f7bc167efebc649b19a7f4` |
| Issue oder Pull Request | Bei Erstellung keiner |

## Motivation und Problemstellung

libModSecurity v3.0.19 vom 21.12.2026 ist ein Sicherheitsrelease. Das Framework baute
und testete noch mit v3.0.18. Der NGINX-Connector übernimmt außerdem die
Sicherheitskorrekturen von ModSecurity-nginx v1.0.6, und neun C-Fixtures übersetzen mit
diesem Quelltext nicht.

## Betroffene Komponenten und Sicherheitsgrenzen

Die geprüfte Identität von libModSecurity in `ci/lib/common.sh`. Bereitstellung und
Builds akzeptieren nur diesen Tag und Commit. Das offizielle Repository bleibt gleich.

## Akzeptanzkriterien

- Tag `v3.0.19` und Commit `3e7c72a5da28805b9b39b1f08da86eebe4b48aa1` gehören im
  offiziellen Repository zusammen.
- Der Test der Compiler-Anleitungen erwartet dieselbe Identität.
- Die neun NGINX-Fixture-Module bestehen mit dem Connector vor und nach dieser Änderung.

## Untersuchte Alternativen

Bei v3.0.18 zu bleiben wurde verworfen, weil die veröffentlichten Meldungen dort offen
bleiben.

## Implementierungsentscheidung

Nur Tag und Commit ändern sich. Die Anleitungen im Connector-Repository folgen über
dessen Workflow für das Submodul-Update. Die Fixtures erhalten die neuen Felder und
Host-Stubs. Ein neuer Test deckt eine Fehlerseite ab, die ein Header-Filter ersetzt.

## Geänderte Dateien und Tests

`ci/lib/common.sh`, `test_compiler_guides.py`, neun `test_nginx_*.py`-Module sowie die neu erzeugten
Inventarbindungen und das Testarchiv.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `git ls-remote` für den Tag im offiziellen Repository | 0 | Tag zeigt auf den Commit | Keiner |
| Build von libModSecurity v3.0.19 und von NGINX 1.31.11 mit dem Connector | 0 | bestanden | Keiner |
| Die neun NGINX-Fixture-Module mit beiden Connector-Ständen | 0 | bestanden | Keiner |
| Werkzeuge für Inventarbindung und Testarchiv mit `--check` | 0 | bestanden | Keiner |

## Sicherheitsauswirkung

Builds und Tests nutzen das Release mit den veröffentlichten Korrekturen. Es prüft
Multipart strenger, daher werden manche fehlerhaften Anfragen abgewiesen, die vorher
angenommen wurden.

## Dokumentation und Runtime-Evidenz

Paariger Record ergänzt. Es wird keine Runtime-Evidenz beansprucht.

## Nicht ausgeführte Prüfungen

Vollständige Runtime-Läufe der Connectoren übernimmt die CI.

## Einschränkungen und Restrisiko

Das Connector-Repository nutzt das neue Release erst nach seinem Submodul-Update.

## Finaler Diff- und Review-Status

Der Autor hat den finalen Diff, Whitespace und das Fehlen von Secrets geprüft.
Unabhängiges Review und CI stehen aus.
