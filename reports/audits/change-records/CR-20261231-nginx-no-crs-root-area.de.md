# Change Record: CR-20261231-nginx-no-crs-root-area

**Sprache:** [English](CR-20261231-nginx-no-crs-root-area.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-nginx-no-crs-root-area |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `075daef5b600d07217d1991964836240196bc90f` |
| Issue oder Pull Request | [#7](https://github.com/Easton97-Jens/ModSecurity-native-test-framework/pull/7) und die Nachbesserung dazu |

## Motivation und Problemstellung

Der NGINX-Job des No-CRS-Workflows im Parent endet immer blockiert mit Exit 77.
`run-no-crs-baseline.sh` schaltet die Docroot-Projektion ein, der Job übergibt
dafür aber keinen Pfad. Der Harness braucht außerdem einen Root-Master und lehnt
Ausgaben unterhalb eines Verzeichnisses ab, das einem unprivilegierten Benutzer
gehört. Der Job erfüllt beide Bedingungen nicht.

## Betroffene Komponenten und Sicherheitsgrenzen

Die No-CRS-Composite-Action und ein neues Lifecycle-Skript. Die Grenze ist die
Nutzung von Root auf dem gehosteten Runner. Der Harness und seine Prüfungen
ändern sich nicht.

## Akzeptanzkriterien

- Der NGINX-Smoke besteht beide Baseline-Fälle.
- Nur der NGINX-Smoke läuft als Root. Bereitstellung, Build, Validierung und
  Upload bleiben unprivilegiert.
- Apache, HAProxy und lighttpd behalten ihren bisherigen Weg.

## Untersuchte Alternativen

Den Smoke mit einfachem `sudo` zu starten scheitert, weil die übergeordneten
Verzeichnisse dem Runner gehören. Diese Prüfung oder die Root-Anforderung zu
lockern wurde verworfen: Das würde die Isolation schwächen, die der Harness
nachweist.

## Implementierungsentscheidung

Für NGINX legt die Action ein frisches, Root gehörendes Verzeichnis unter `/tmp`
mit Modus 0711 an. Der Runner baut in dessen Unterverzeichnis `verified`. Danach
prüft `run-nginx-no-crs-isolated.sh` diese Pfade, übergibt das Unterverzeichnis
an Root und führt nur `make runtime-smoke-nginx` als Root aus. Root erhält über
`env -i` eine geschlossene Variablenliste. Mit `umask 066` kann der Worker
Verzeichnisse durchqueren, sie aber nicht auflisten und keine privaten Dateien
lesen. Ein Exit-Trap gibt den Baum an den Runner zurück, auch nach einem Fehler.
Danach macht der Trap das äußere Verzeichnis lesbar, weil die unprivilegierte
Evidenzprüfung jedes übergeordnete Verzeichnis öffnet.

Die erste Fassung des Skripts nutzte Bash-Arrays. Der Parent-Lint prüft jedes
Lifecycle-Skript mit `sh -n`, deshalb brach das Submodul-Update dort ab. Die
Nachbesserung nutzt POSIX-Shell mit denselben Prüfungen und derselben
Variablenliste, und ein Test prüft das Skript mit `sh` und `bash`.

## Geänderte Dateien und Tests

- `.github/actions/connector-ci/reusable-five-connectors-profile/no-crs/action.yml`
- `connector_suite/modsecurity_connector_ci/runtime/lifecycle/run-nginx-no-crs-isolated.sh`
- `ci/checks/security/connector_action_pins.py` und der zugehörige Test: geprüfter
  Digest der geänderten Action.
- `connector_suite/reports/testing/test-selection-archive.generated.json`: für die
  neuen Tests neu erzeugt.
- `tests/ci_security/test_nginx_no_crs_isolated.py`: Ablehnung falscher Pfade,
  geschlossene Umgebung und Root nur für NGINX.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder freigegebener Evidenzpfad |
| --- | --- | --- | --- |
| No-CRS-Workflow im Parent vor der Änderung | 1 | NGINX blockiert mit Exit 77 | [52939778203](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp/actions/runs/52939778203) |
| No-CRS-Workflow im Parent mit Framework `4c1ec18` | 0 für alle vier Connector-Jobs | NGINX, Apache, HAProxy und lighttpd bestehen | [52979420714](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp/actions/runs/52979420714) |
| Submodul-Update im Parent mit `ce24c04` | 1 | `sh -n` lehnt die erste Skriptfassung ab | [53023626745](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp/actions/runs/53023626745) |
| `sh -n` über alle Connector-Skripte, nach der Nachbesserung | 0 | Bestanden | Lokaler Lauf, nicht aufbewahrt |
| `run-nginx-no-crs-isolated.sh` lokal, als Root aufgerufen | 0 | PASS, beide Fälle | Lokaler Lauf, nicht aufbewahrt |
| `python -m unittest discover -s tests/ci_security` | 0 | 466 Tests bestehen | Lokaler Lauf, nicht aufbewahrt |
| `make check-change-records check-bilingual-docs check-doc-links` | 0 | Bestanden | Lokaler Lauf, nicht aufbewahrt |
| `make lint`, `zizmor --offline .github` | 0 | Bestanden | Lokaler Lauf, nicht aufbewahrt |
| `make check-github-actions-pins check-github-actions-permissions` | 0 | Bestanden | Lokaler Lauf, nicht aufbewahrt |

## Sicherheitsauswirkung

Der NGINX-Job führt Repository-Code jetzt als Root auf einem kurzlebigen
gehosteten Runner aus. Der Exact-Head-Job für NGINX tut das bereits. Keine
Prüfung wird gelockert.

## Dokumentation und Runtime-Evidenz

Dieser Record ist die einzige Dokumentationsänderung. Der oben
genannte Workflow-Lauf ist die Runtime-Evidenz. Er nutzte einen temporären
Parent-Branch, der auf diesen Framework-Branch zeigte.

## Nicht ausgeführte Prüfungen

Der No-CRS-Workflow wurde nach dem Merge von Framework-`master` (#6, #8) und
nach den letzten Skriptänderungen nicht wiederholt: Das Skript leitet das äußere
Verzeichnis jetzt aus `VERIFIED_RUN_ROOT` ab, statt eine zweite Variable zu lesen,
und ist POSIX-Shell.
Der lokale Smoke wurde mit dieser Fassung wiederholt. Die lokalen
Tests nutzten Python 3.15.0b4 statt der gepinnten Version 3.15.3.

## Einschränkungen und Restrisiko

Der Parent nutzt diese Änderung erst, wenn seine Framework-Revision aktualisiert
ist.

## Finaler Diff- und Review-Status

Der Diff enthält nur die oben genannten Dateien und die Record-Indizes. Keine
Secrets und keine Submodul-Änderungen.
