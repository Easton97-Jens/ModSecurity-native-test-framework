# Change Record: CR-20261231-connector-repository-name

**Sprache:** [English](CR-20261231-connector-repository-name.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261231-connector-repository-name |
| UTC-Datum | 2026-12-31 |
| Framework-Basisrevision | `ce24c043` mit der Testreparatur aus Pull Request 9 |
| Issue oder Pull Request | Bei Erstellung des Records keiner |

## Motivation und Problemstellung

Der Connector liegt in `Easton97-Jens/ModSecurity-native-c-cpp`. Zwei geschützte
Workflows verlangten noch den früheren Namen `Easton97-Jens/ModSecurity-conector`,
daher starteten ihre Jobs nie. Zwei nächtliche Workflows testeten das aktuelle
Framework gegen das frühere Connector-Repository.

## Betroffene Komponenten und Sicherheitsgrenzen

Der geschützte NGINX-Exact-Head-Workflow mit Dispatcher, Launcher und Ergebnisprüfer,
der vertrauenswürdige lighttpd-Namespace-Workflow und die zwei On-Demand-Workflows.
Der Repository-Name ist Teil der Vertrauensprüfung der geschützten Workflows.

## Akzeptanzkriterien

- Bedingungen, API-Adressen, Checkouts und Evidenzprüfungen nutzen denselben aktuellen
  Namen.
- Die Bedingungen bleiben exakt. Kein zweiter Repository-Name wird akzeptiert.
- Der lighttpd-Workflow holt die Framework-Revision aus dem aktuellen
  Framework-Repository.

## Untersuchte Alternativen

Beide Namen zu akzeptieren wurde verworfen, weil es die Vertrauensgrenze erweitert.
`${{ github.repository }}` wurde verworfen, weil eine Bedingung nicht ihrem eigenen
Aufrufer vertrauen darf.

## Implementierungsentscheidung

Der Name ist in diesen Komponenten und ihren Tests ersetzt. Die zwei geprüften
Quell-Hashes sind angepasst. Der frühere Name bleibt, wo er eine Tatsache der
Vergangenheit oder ein unveränderlicher Verweis ist:

- Der geschützte NGINX-Root-Broker ruft einen Workflow bei Commit `8ae707d7` des
  früheren Repositorys auf. Diesen Commit gibt es im aktuellen Repository nicht, und
  sein Inhalt verlangt den früheren Namen. Ein neuer Name im Aufrufer würde den Fehler
  nur verschieben.
- SonarQube, die CodeQL-Grenztests und der Header-Fuzz-Test nutzen feste Revisionen,
  die es nur im früheren Repository gibt. Diese Jobs funktionieren.
- Lokale Verzeichnisnamen, archivierte Berichte und Links auf frühere Pull Requests.

## Geänderte Dateien und Tests

Vier Workflows, drei Broker-Skripte, der Hash der Git-Richtlinie des Connectors in
`.codex/inheritance-manifest.toml`, `connector_action_pins.py`, fünf Testmodule sowie
die neu erzeugten Inventarbindungen und das Testarchiv.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| 16 Connector-Module zu den Exact-Head-, Broker- und lighttpd-Dispatch-Workflows | 0 | bestanden | Keine |
| `unittest discover` für `tests/ci_security` | 0 | 471 bestanden | Keine |
| `check-workflow-action-pins.py`, `check-github-actions-workflows.py` | 0 | bestanden | Keine |
| `make check-documentation`, Werkzeuge für Inventarbindungen und Testarchiv mit `--check` | 0 | bestanden | Keine |

## Sicherheitsauswirkung

Die geschützten Jobs können nach einem manuellen Start durch den Eigentümer auf dem
geschützten `master` wieder anlaufen. Ihre übrigen Bedingungen sind unverändert.

## Dokumentation und Runtime-Evidenz

Gepaarter Record und Index aktualisiert. Es wird keine Runtime-Evidenz beansprucht.

## Nicht ausgeführte Prüfungen

Kein geschützter Workflow wurde gestartet. Der Exact-Head-Job braucht einen eigenen
selbst gehosteten Runner.

## Einschränkungen und Restrisiko

Der geschützte NGINX-Root-Broker startet weiterhin nicht. Er braucht eine neue geprüfte
Broker-Revision im aktuellen Repository. Die Änderung erreicht den Connector mit dem
nächsten Submodul-Update.

## Finaler Diff- und Review-Status

Der Autor hat den finalen Diff, Leerraum und das Fehlen von Secrets geprüft.
Unabhängiges Review und CI stehen aus.
