# Change Record: CR-20261231-connector-test-module-repair

**Sprache:** [English](CR-20261231-connector-test-module-repair.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-connector-test-module-repair |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `c02a17a95e5ecd9c3c21db6a41b78633a7c0230b` |
| Issue oder Pull Request | Bei Erstellung des Records keiner |

## Motivation und Problemstellung

37 On-Demand-Testmodule der nativen Connectoren schlugen fehl: NGINX 26, HAProxy 5,
Apache 4 und lighttpd 2. Die meisten passten nicht mehr zum Connector-Code, zu den
Workflows oder zum Aufbau des Frameworks. Ein rotes Modul beweist nichts, daher
waren die Verträge hinter diesen Modulen ungeprüft.

## Betroffene Komponenten und Sicherheitsgrenzen

Die 37 Module, eine gemeinsame Testhilfe, der begrenzte NGINX-Fall-Runner, ein Aufruf
im NGINX-Smoke-Harness und der NGINX-Adoption-Checker. Der begrenzte Runner
überschreitet über `sudo` eine Rechtegrenze.

## Akzeptanzkriterien

- Jedes der 37 Module besteht mit dem aktuellen Connector-`master`.
- Die NGINX-Module bestehen auch mit der nativen Streaming-Variante, die im Review ist.
- Keine Prüfung wird abgeschwächt, um grün zu werden. Ein Test entfällt nur, wenn
  sein Produkt nicht mehr existiert.
- Absichtliche Fehler im Produktcode oder Workflow lassen die Module fehlschlagen.

## Untersuchte Alternativen

Das Entfernen der Module wurde verworfen, weil ihre Produkte noch existieren. Das
Überspringen wurde verworfen, weil es die fehlende Abdeckung verdecken würde.

## Implementierungsentscheidung

Jeder Test folgt dem heutigen Verhalten und behält seine ursprüngliche Aussage. Das
Modul zum HAProxy-Evidenz-Workflow ist neu geschrieben: HAProxy hat diesen Workflow
mit Framework-PR #306 verlassen, daher gibt es seine Schritte für Projektion,
Verifikation und Upload nicht mehr. Das Modul beweist nun, dass HAProxy vor dem Start
einer Laufzeit abgelehnt wird und dass der verbleibende privilegierte Schritt seine
Grenze behält.

Vier Fehler lagen in den Werkzeugen und nicht in den Tests:

- Der begrenzte NGINX-Runner startete Framework-Hilfen ohne ihre Importpfade, band
  veraltete Dateiorte und erwartete je Variante einen entfernten Fall zu viel. Er
  übergibt nun eine ausdrückliche Umgebung, bindet die heutigen Orte und erwartet 59
  und 60 Fälle. Der privilegierte Schritt nutzt Python `-P` statt `-I`, weil `-I` den
  nötigen festen `PYTHONPATH` ignoriert. `sudo env -i` entfernt weiterhin die
  Umgebung des Aufrufers.
- Das NGINX-Smoke-Harness leitete das erlaubte Ausgabeverzeichnis aus dem Ergebnispfad
  ab, daher erlaubte sich jeder Pfad selbst. Es nutzt nun das geprüfte Log-Verzeichnis.
  Zwei grüne Module erwarteten den alten Wert und sind angepasst.
- Der Adoption-Checker akzeptierte einen zurückhaltenden Connector, der seine
  Antwort-Header bei einem wiederholten Aufruf des Header-Filters freigibt.
- Der Adoption-Checker akzeptierte eine geänderte Header-Weitergabe in der
  Streaming-Variante.

Die Tests der geschützten Workflows prüfen nun jeden Job für sich. Eine Textsuche über
die ganze Datei übersah eine abgeschwächte Kopie einer Bedingung oder Berechtigung.

## Geänderte Dateien und Tests

Geändert: `run-bounded-nginx-cases.py`, `run_nginx_smoke.sh`,
`check-nginx-common-adoption.py`, `header_driver_test_support.py`, die Testmodule in
diesem Diff sowie die neu erzeugten Inventarbindungen und das Testarchiv.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| 36 Module, Connector `bd57445` | 0 | bestanden | Keine |
| 36 Module, native Streaming-Variante | 0 | bestanden, ein Test übersprungen, weil er nur die zurückhaltende Variante betrifft | Keine |
| `test_nginx_common_adoption`, jede Testmethode einzeln, beide Varianten | 0 | je Variante 135 bestanden, einschließlich Skips für die nicht zutreffende Variante | Keine |
| rund 800 einzelne Fehler als Stichprobe in Produktcode und Workflows | nicht anwendbar | jedes Modul erkannte mindestens einen passenden Fehler; die meisten nicht erkannten liegen außerhalb der Aussage des Moduls | Keine |
| alle übrigen Connector-Module, verglichen mit der Basis-Revision in derselben Umgebung | 1 | 60 Module außerhalb dieses Umfangs schlagen mit denselben Tests fehl wie vorher; kein neuer Fehler | Keine |
| `unittest discover` für `tests/ci_security`, `contract_api`, `workflow_contract`, `makefile_contract` | 0 | bestanden | Keine |
| `make check-documentation` | 0 | bestanden | Keine |
| Werkzeuge für Inventarbindungen und Testarchiv mit `--check` | 0 | aktuell | Keine |

## Sicherheitsauswirkung

Im Connector wurde keine Sicherheitslücke behoben. Der Adoption-Checker lehnt nun zwei
unsichere Quelländerungen ab, die er vorher akzeptierte, und das NGINX-Test-Harness
schreibt kein Fallergebnis mehr außerhalb seines Log-Verzeichnisses.

## Dokumentation und Runtime-Evidenz

Gepaarter Record und Index aktualisiert. Es wird keine Runtime-Evidenz beansprucht.

## Nicht ausgeführte Prüfungen

Kein kanonischer No-CRS- oder CRS-Lauf, kein Lauf eines geschützten Workflows und kein
echter `sudo`-Lauf des begrenzten NGINX-Runners.

## Einschränkungen und Restrisiko

Die Stichprobe ist kein vollständiger Mutationstest. Die geschützten Workflows
verlangen weiterhin den früheren Repository-Namen `ModSecurity-conector`. Die Tests
beschreiben diesen Zustand und ändern ihn nicht, daher starten diese Jobs im aktuellen
Repository nicht.

## Finaler Diff- und Review-Status

Der Autor hat den finalen Diff, Leerraum und das Fehlen von Secrets geprüft.
Unabhängiges Review und CI stehen aus.
