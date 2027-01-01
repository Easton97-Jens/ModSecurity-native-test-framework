# Änderungsnachweis: native NGINX-Kernereignisse

**Sprache:** [English](CR-20270101-nginx-core-event-roles.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-nginx-core-event-roles |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `330ebacf3396e49c983b4de876c63ff08a3a52ae` |
| Issue oder Pull Request | Im aufgabeneigenen Pull Request dokumentiert |

## Motivation und Problemstellung

Der gemeinsame Kernprüfer weist gültige native NGINX-Ereignisrollen zurück. Die
echte Streaming-Barriere wird während Append beobachtet; die Regelentscheidung
folgt bei EOS. Der Prüfer sucht die Barriere-Felder nur in Regelereignissen.
Außerdem zählt er den nativen Abschluss und das EOS-Zustandsflag der daraus
folgenden Intervention als zwei Engine-Abschlüsse.

## Betroffene Komponenten und Sicherheitsgrenzen

Nur Framework-eigene gemeinsame Nachweisauswertung und Offline-Regressionen.
Parent-Connectorcode, Ereigniserzeuger, Rohbelege, Quellidentität, Schemas,
Isolation und Datenschutzkontrollen bleiben unverändert. Parent-Gitlink:
`update_required` nach gesonderter Framework-Auslieferung. MRTS: `default_read_only`.

## Akzeptanzkriterien

Eine echte kanonische Safe-Regelentscheidung und eine native Append-Beobachtung
derselben Transaktion, desselben Connectors, derselben Integration und Phase
verlangen. Genau einen nativen Abschluss und eine passende Safe-Intervention
bei EOS mit gleichen gültigen Byte-Zählern und ohne zusätzlichen EOS-Datensatz
verlangen. Fehlende, doppelte, fremde und widersprüchliche Belege müssen scheitern.
Die Genau-einmal-Prüfung anderer Hosts und die kompakte Parent-Auswahl erhalten.

## Untersuchte Alternativen

Eine Append-Beobachtung an ein späteres Regelereignis anzuhängen würde ihre
Zeitpunkte vermischen. Jedes `eos_seen`-Zustandsflag als Engine-Aufruf zu zählen
weist den vorhandenen Erzeugervertrag mit zwei Rollen zurück. Der Leser kann
beide Datensätze und ihre kausale Zuordnung direkt und unverändert prüfen.

## Implementierungsentscheidung

Zuerst die native Regelentscheidung auflösen, dann nur native Append-Beobachtungen
derselben Transaktion für die beiden Barriere-Fälle auswählen. Das vorhandene
NGINX-Abschluss-/Interventionspaar anhand von Rolle, Message-ID, Aktion, Modus,
sichtbarem Status und gleichen nichtnegativen Zählern prüfen. Andere Hosts
behalten die bisherige Ein-Ereignis-EOS-Prüfung. Der neue Framework-Selbsttest
wird durch `make lint` ausgeführt.

## Geänderte Dateien und Tests

Gemeinsamer Leser, drei Framework-Regressionen, ihr Make-Ziel, das generierte
Spezialistenarchiv, EN/DE-Testanleitung und dieses Nachweispaar. Gegenproben
decken fremde deklarierte Transaktions-IDs, falschen Connector, Integration,
Phase oder Rolle, fehlende Regelentscheidungen, falsche Barriere-Flags,
fehlende/doppelte/unbekannte EOS-Datensätze, falsche Entscheidungen und
widersprüchliche Zähler ab.

Der Sonar-Nachtrag teilt die Modul-Lader-Voraussetzung in zwei Prüfungen auf,
damit ein Fehler die fehlende Komponente direkt benennt; das Testverhalten bleibt gleich.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Ergebnis | Run-ID oder freigegebener Nachweispfad |
| --- | --- | --- | --- |
| Bisheriger gemeinsamer Leser gegen eingefrorene Vier-Host-Bundles | 1 | Drei NGINX-Auswertefehler reproduziert | Private Aufgabennachweise |
| `python -P -m unittest -v modsecurity_connector_tests.test_six_connector_core_completion` | 0 | Fünf bestehende Vertragsmethoden bestehen | Private Aufgabennachweise |
| `make test-native-core-event-contract` | 0 | Drei neue Selbsttests mit Gegenproben bestehen | Private Aufgabennachweise |
| Korrigierter gemeinsamer Leser gegen dieselben unveränderten Bundles | 0 | Reine Leserregression für alle vier Hosts bestanden | Private Aufgabennachweise |
| `ci/tools/sync-maintenance-test-views.py --write` | 0 | Gepflegter Generator ergänzt drei Spezialistendefinitionen; Standardauswahl unverändert | Keine |

| Erstes `make lint` mit privater Berichtspfad-Überschreibung | 2 | Reguläre Testgruppen abgeschlossen; Berichtsleser lehnt den unzulässigen Eingabepfad ab | Private Aufgabennachweise |
| Verbliebene unveränderte Lint-Befehle mit vorgesehenem Framework-Berichtseingang | 0 | Promotionsschutz, Datenflussprüfungen, Katalog, Bereitstellung und Dokumentation bestehen | Private Aufgabennachweise |
| `make check-documentation` | 0 | Links, Sprachpaare, Quellpfade, Nachweise und Aktualitätsprüfung bestehen | Private Aufgabennachweise |

Der anfängliche Sammelfehler bleibt dokumentiert. Danach wurden übertragene
Zeilenenden auf Linux-Format vereinheitlicht und Quellhashes neu erzeugt.
Gezielte Tests, Format- und Auslieferungsprüfung werden für diese exakten Bytes
wiederholt. Der vollständige aktuelle `make lint`-Aufruf bleibt ein verpflichtendes
gehostetes CI-Gate; kein fehlgeschlagener lokaler Aufruf wird als bestanden umbenannt.

## Sicherheitsauswirkung

Dies korrigiert die Kompatibilität eines zu Unrecht ablehnenden Lesers, keine
Produkt-Sicherheitslücke. Die erforderlichen Beobachtungen bleiben Pflicht;
ihre Rollen- und Transaktionszuordnung wird enger geprüft. Keine Sicherheits-
Remediation, Berechtigungsänderung, Rohdatenumschreibung oder Lockerung von
Quell-, Datenschutz- und Laufzeitprüfungen wird vorgenommen.

## Dokumentation und Runtime-Evidenz

Die zweisprachige Testanleitung beschreibt den Framework-Selbsttest und seinen
Umfang. Lesende Prüfungen vorhandener privater Host-Belege prüfen den Leser;
sie sind kein neuer Hostlauf und promoten keine Connector-Readiness. Advisory
und Rohbelege bleiben privat. Offizielle Parent-Pin-Integration und finale
Hostabnahme bleiben eigene Auslieferungsanforderungen.

## Nicht ausgeführte Prüfungen

Neue Hostläufe, Lastkampagnen und tiefe Sicherheitsprüfungen gehören nicht zu
dieser Leserkorrektur. Integration des exakten aktuellen Stands und Laufzeitgates
bleiben für den gesonderten Parent-Release-Auftrag erforderlich. Gehostete CI
wird am aktuellen PR nachgewiesen.

## Einschränkungen und Restrisiko

Die NGINX-Rollenprüfung beschreibt den aktuellen nativen Ereignisvertrag.
Künftige Änderungen des Erzeugers benötigen eigene Leser- und Regressionsprüfung.
Offline-Fixtures und lesende Wiederholung belegen weder Produktiveinsatz noch
vollständige Protokollabdeckung.

## Finaler Diff- und Review-Status

Separater Framework-Worktree; Parent- und MRTS-Pins bleiben unverändert. Der
finale Kandidat muss die gepflegten Prüfungen und den redigierten Auslieferungsscan
bestehen. Integration in Framework-master verlangt eine eigene ausdrückliche
Freigabe. Kein Master-Direktpush, Force-Push, Gate-Bypass oder automatischer Merge.
