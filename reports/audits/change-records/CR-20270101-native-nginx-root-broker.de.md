# Change Record: CR-20270101-native-nginx-root-broker

**Sprache:** [English](CR-20270101-native-nginx-root-broker.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-native-nginx-root-broker |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `7e649ea45011e6441b49b3ca9bc1481618e507ed` |
| Issue oder Pull Request | Pull Request dieses Branches |

## Motivation und Problemstellung

Der geschützte NGINX-Root-Workflow kann nicht starten. Sein Caller und der
weiterleitende Framework-Workflow nennen einen Commit des abgelösten
Connector-Repositorys. Dieser Commit verlangt auch den alten Repository-Namen. In
der Historie des aktuellen Repositorys gibt es ihn nicht, deshalb reicht eine
Umbenennung nicht.

## Betroffene Komponenten und Sicherheitsgrenzen

Der geschützte NGINX-Root-Job und das Broker-Programm, das er startet. Die Grenze ist
der Übergang vom unprivilegierten Build zu festen Root-Aktionen auf einem gehosteten
Runner. Die Menge der festen Root-Aktionen bleibt gleich, und der Broker erhält eine
zusätzliche Zulassungsprüfung.

## Akzeptanzkriterien

- Das Framework besitzt den echten Root-Job für das aktuelle Connector-Repository.
- Job-Inhalt, Connector-Gitlink und Broker-Programm stammen aus einer
  Framework-Revision, und der Job weist das vor jedem Build nach.
- Root startet nur den Broker, und nur über den authentifizierenden
  Connector-Einstieg `ci/run-trusted-framework.py`.
- Die Varianten ohne CRS und mit CRS bestehen lokal mit echtem NGINX-Start als Root.

## Untersuchte Alternativen

Den alten Commit im aktuellen Repository wiederherzustellen wurde verworfen: Das
brächte den alten Repository-Namen und NGINX 1.31.4 zurück. Den Job vom beweglichen
Connector-`master` aus aufzurufen wurde verworfen, weil Root nur geprüften, gepinnten
Code ausführen darf.

## Implementierungsentscheidung

`connector-nginx-root-broker-historical.yml` enthält statt eines weiterleitenden
Aufrufs den Job `trusted-root-smoke`. Der Job-Inhalt ist der geprüfte des abgelösten
Brokers. Diese Punkte unterscheiden sich:

- Er nutzt den aktuellen Repository-Namen und NGINX 1.31.11 mit geprüftem Digest.
- Das Broker-Programm liegt jetzt im Framework. Eine gemeinsame Shell-Funktion
  vergleicht den Connector-Einstieg, `ci/run-trusted-framework.py` und das
  Broker-Programm vor jeder Nutzung mit ihren Git-Objekten. Der Einstieg
  authentifiziert das Programm erneut und startet es aus einer versiegelten Kopie.
- Eine neue Prüfung verlangt, dass der geschützte Connector-Einstieg genau die
  Framework-Revision wählt, die der Caller nennt.
- Der Komponenten-Build liefert PCRE2 inzwischen mit und bindet es über einen
  Laufzeitpfad. Der Broker lehnt Laufzeitpfade ab, weil Root damit Bibliotheken aus
  einem Verzeichnis des unprivilegierten Runners laden könnte. Unter dem Vertrag
  `protected-nginx-broker` bindet der Build deshalb das PCRE2 der Distribution und
  setzt keinen Laufzeitpfad. Alle anderen Builds behalten das mitgelieferte PCRE2.
- Der Broker prüft jetzt auch die NGINX-Binärdatei auf Laufzeitpfade. Bisher prüfte
  er nur das Modul und libModSecurity.
- Der erste vollständige lokale Lauf der Root-Aktionen zeigte Fehler, die kein Test mit
  Attrappen finden konnte. Sie sind behoben:
  - `nginx -t` hinterlässt eine leere PID-Datei. `start` las sie, statt auf die PID zu
    warten. Der Konfigurationstest entfernt jetzt die leere Datei, und `start` wartet
    auf Inhalt.
  - Ein fehlgeschlagener `start` holte seinen Kindprozess nicht ab und verdeckte den
    ersten Fehler mit einer Zeitüberschreitung. Er holt ihn jetzt ab.
  - Der NGINX-Worker erreichte sein Dokumentverzeichnis nicht, weil die zwei
    Broker-Verzeichnisse darüber nur Root und die Runner-Gruppe zuließen. Sie haben
    jetzt den Modus `0711`: Andere Benutzer können hindurch, sie aber nicht auflisten.
    Jedes Verzeichnis darunter verweigert anderen Benutzern weiterhin jeden Zugriff.
  - `stop` verwarf den Vermerk, dass das Profil geprüft ist, deshalb ließ sich die
    Evidenz danach nicht schreiben. Es behält jetzt einen vorhandenen Vermerk und setzt
    nie selbst einen.
  - NGINX öffnete sein frühes Fehlerprotokoll unter dem Build-Präfix, das dem
    unprivilegierten Build-Benutzer gehört. Jeder Start nennt jetzt das Protokoll im
    Broker-Verzeichnis.
  - Der Schritt, der CRS holt, nannte das Framework-Verzeichnis nicht, das der
    Provisioner verlangt.
  - CRS 4.30.0 liefert drei leere Plugin-Dateien statt einer. Der Broker lässt genau
    diese drei zu, jede an ihr Git-Objekt gebunden.
  - Im CRS-Bündel fehlten die Listen `rules/*.data`, die die Regeln lesen. Es enthält sie
    jetzt. Sie werden wie jede andere Datei geprüft und nie als Konfiguration
    eingebunden.
  - ModSecurity legt das serielle Audit-Log an, während NGINX seine Konfiguration lädt.
    Der Broker verlangte, dass es fehlt. Es darf vor der ersten Anfrage jetzt auch leer
    sein.

Die Datei behält ihren Namen, weil der Connector-Einstieg und dessen
Update-Werkzeuge auf sie verweisen. Der Caller bleibt vorerst unverändert: Er muss
einen Connector-Commit pinnen, der diese Framework-Revision bereits auswählt. Eine
folgende Änderung pinnt ihn.

## Geänderte Dateien und Tests

- `.github/workflows/connector-nginx-root-broker-historical.yml`
- `connector_suite/modsecurity_connector_ci/runtime/broker/nginx_root_broker.py`:
  Repository-Name, NGINX-Version, Laufzeitpfad-Prüfung der Binärdatei und die oben
  genannten Korrekturen.
- `connector_suite/modsecurity_connector_ci/provisioning/components/prepare-runtime-components.py`:
  PCRE2-Bindung des geschützten Vertrags.
- `modsecurity_test_framework/workflow_sources.py`,
  `connector_suite/modsecurity_connector_ci/checks/common/check-python-version-contract.py`
  und `ci/checks/security/connector_action_pins.py`: Verträge des neuen Jobs.
- Tests dieser Dateien, das aktive Testinventar und das erzeugte Testarchiv.
- `docs/connector-integration.de.md`,
  `docs/testing/protected-nginx-caller-projection.de.md` und ihre englischen
  Gegenstücke.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder freigegebener Evidenzpfad |
| --- | --- | --- | --- |
| Alle Schritte von Caller und Root-Workflow lokal, unprivilegierter Benutzer mit `sudo`, ohne CRS | 0 | PASS, NGINX 1.31.11 als Root mit unprivilegiertem Worker, 200 und 403, Aufräumen PASS | Lokaler Lauf, nicht aufbewahrt |
| Dasselbe mit CRS | 0 | PASS, CRS 4.30.0 mit Regel 949110 im Audit-Log, Aufräumen PASS | Lokaler Lauf, nicht aufbewahrt |
| Evidenzprüfung des Callers für beide Varianten | 0 | PASS | Lokaler Lauf, nicht aufbewahrt |
| 20 betroffene Testmodule vor und nach der Änderung | 1 | Kein neuer Fehler; die übrigen Fehler treten auch ohne diese Änderung auf | Lokaler Lauf, nicht aufbewahrt |
| `make lint`, jeder Schritt | 0 | PASS | Lokaler Lauf, nicht aufbewahrt |

## Sicherheitsauswirkung

Der Root-Job führt jetzt Code der aktuellen Repositorys aus. Connector und Framework
bleiben auf vollständige Commit-IDs gepinnt, und beide müssen zur geprüften Kette
gehören. Der Job behält `contents: read`, akzeptiert nur einen manuellen Start auf dem
geschützten `master` und erhält keine Secrets.

## Dokumentation und Runtime-Evidenz

Die oben genannten Dokumente beschreiben den neuen Job. Die lokalen Läufe sind keine
Evidenz für einen gehosteten Lauf.

## Nicht ausgeführte Prüfungen

Der gehostete Workflow kann erst laufen, wenn der Connector diese Revision pinnt und
der Caller diesen Connector-Commit.

## Einschränkungen und Restrisiko

Bis der Caller neu gepinnt ist, startet der geschützte Workflow weiterhin nicht. Die
lokalen Läufe nutzten Ubuntu 24.04 statt des gehosteten Ubuntu 26.04. Das geschützte
Profil prüft das PCRE2 der Distribution, nicht das gepinnte.

## Finaler Diff- und Review-Status

Der Diff enthält nur die oben genannten Dateien und die Record-Indizes. Keine Secrets
und keine Submodul-Änderungen.
