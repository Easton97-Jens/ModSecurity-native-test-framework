# Change Record: CR-20261230-nginx-canonical-streaming

**Sprache:** [English](CR-20261230-nginx-canonical-streaming.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261230-nginx-canonical-streaming |
| Datum (UTC) | 2026-12-30 |
| Framework-Basisrevision | `6bd0af99f06f2b133ed86ecbc6ad03f65bf2691e` |

## Motivation und Problemstellung

Der gewählte NGINX-Streamingpfad hält kleine Antworten nicht mehr zurück. Drei
native lokale Safe-Operationen verlangten weiterhin eine vorherige 403-Sperre.
Vier Parserkontrollen prüften native Zeitstempelkennungen fälschlich als Run-IDs.
Eine statische Strict-Probe mit bekannter Länge konnte ihre vollständigen Bytes
vor dem nativen Abschlussabbruch ausliefern und damit keinen unvollständigen
Clienttransfer nachweisen.

## Betroffene Komponenten und Sicherheitsgrenzen

Framework-eigener Katalog, geschlossene Operationsschemata, Runner, Prüfer,
Fixtures und Tests. Parent-Produktcode, Gitlinks, andere Hosts und MRTS bleiben
getrennt. Diese Änderung allein stuft keine Runtime-Capability hoch.

## Akzeptanzkriterien

Echte Parserkontrollen mit 400/200, eindeutiger nativer Transaktion und Cleanup;
vollständige kleine Safe-Antwort mit echter P4-Log-only-Entscheidung, exakten
Nutzbytes, EOS und Cleanup; unvollständiges Strict-Framing mit anschließender
unabhängiger erfolgreicher Anfrage am lebenden Worker. Quellen-, Lauf- und
Artefaktbindung erhalten und beschädigte Belege zurückweisen.

## Untersuchte Alternativen

Status 200 unter den alten Deny-Identitäten würde eine Sperre vortäuschen. Ein
internes Abbruchereignis als beobachteten Clientabbruch zu werten würde die
Transportanforderung verlieren. Beide Möglichkeiten sind verworfen.

## Implementierungsentscheidung

Drei doppelte lokale NGINX-Operationen werden im ausdrücklich benannten Fall
`phase4_safe_local_response` zusammengeführt. Die bisherigen generischen
403-Verträge bleiben für die anderen Hosts erhalten und gelten für diesen
NGINX-Pfad als nicht anwendbar. Ihre Vorabsperrabdeckung entfällt und wird nicht
als bestanden ausgegeben. Beide kanonischen Strict-Identitäten erhalten je eine
frische synchronisierte native Sequenz mit unvollständigem Framing und
unabhängiger Folgeanfrage. Die alte statische Probe beschreibt ihr gesondertes
Abschlussverhalten bei bekannter Länge und erfüllt keine kanonische Abnahme
eines Clientabbruchs.

## Geänderte Dateien und Tests

Geschlossener Katalog, Schema, Dispatcher, Leser und Projektionsvertrag werden
gemeinsam geändert. Die Parserkontrolle akzeptiert ausschließlich die begrenzte
native Standardform einschließlich Millisekundenpunkt. Eindeutigkeit, URI,
native Ereignisse, 400/200 und Cleanup bleiben Pflicht. Regressionen verwerfen
fremde, veraltete oder beschädigte Belege und verhindern ausdrücklich, dass
Safe-Belege eine Vorabsperre behaupten.

## Befehle und Ergebnisse

Die gezielte unittest-Auswahl aus neun Modulen besteht mit allen 143 Methoden.
Nach der ausdrücklichen H1-Bindung beider neuer Strict-Aufrufe bestehen weitere
13 Auswahlmethoden; ihre Belege dürfen keine H2/H3-Abnahme erfüllen. Katalog und
alle vier Dokumentationsprüfungen bestehen. Der offizielle Helfer erneuert nur
vorhandene Quelldigests; alle 66 Standardauswahlen und 100 expandierten Fälle
bleiben unverändert. Das erneuerte Spezialistenarchiv besteht seine Prüfung.

Alle 74 frischen nativen Beobachtungsschichten bestehen mit dem sauberen
privaten Framework-Kandidaten `33aaef9f799ab5b3bea9f20f6a726445d98e0c48` und
unverändertem externem Parent-Quellstand. Beide kanonischen Strict-Identitäten
beobachten unabhängig eine unvollständige Chunked-Antwort mit 10428 Bytes und
anschließend eine vollständige unabhängige 15-Byte-Antwort am lebenden Worker.
Auch die gesonderte endliche Abschlussprobe besteht. Dies sind tatsächliche
Operations-/Smoke-Ergebnisse, keine kanonische Endabnahme und keine Behauptung
zum offiziellen Pin. Die Quellenidentitäten bleiben an ihren Originalbelegen.
Keine aufgabeneigenen Runtime-Prozesse bleiben aktiv.

Python-/Shell-Syntax, Inventar-/Archivprüfungen und der Repository-eigene, per
Prüfsumme gesperrte und redigierte Secrets-Scan des exakten Commitbereichs
bestehen. Frühere fehlerhafte Aufruferaufbauten und Regressionen bleiben erhalten.

Ein zweiter frischer nativer Einzelprüflauf besteht 74/74 auf exakt Framework
`2f8b21e279bbb742e63988a67a231b05d9dae687`, ohne Restprozesse oder OOM-Ereignisse.
Diese Belege behalten ihre ursprüngliche Quellenidentität.

Der erste öffentliche PR-Lint fand einen veralteten generierten Paket-
Vertragskatalog. Erneuerung mit
`python ci/tools/generate-framework-contract-catalog.py`; anschließend bestehen
alle 31 Methoden von `make test-contract-api`, einschließlich installierter
externer CLI und der Unterscheidung zwischen Safe-Log-only und vollständiger
endlicher Abschlussantwort. Die Inventarerwartungen bleiben exakt: 169 No-CRS-
Fälle, insgesamt 354 öffentliche Identitäten und 201 YAML-Identitäten. Dieser
Nachtrag ändert nur generierte API-Metadaten, API-Regressionen und diesen
gepaarten Record; native Runtime-Quellen und Originalbelege bleiben unverändert.

## Sicherheitsauswirkung

Keine Produktsicherheitskorrektur und keine neue Tiefenprüfung. Gates,
Credentialregeln, Isolation und Quellensiegel bleiben bestehen. Interne native
Ereignisse und unabhängig beobachteter Clienttransport bleiben getrennt.

## Dokumentation und Runtime-Evidenz

Dieser zweisprachige Change Record dokumentiert die Abdeckungsänderung. Alte
Belege behalten Status und Identität; sie werden nicht für den neuen Vertrag
umgeschrieben. Bestandene Framework-Regressionen sind keine Hostabnahme.

## Nicht ausgeführte Prüfungen

Offizielle CI des exakten Heads und ein neuer kanonischer nativer Lauf folgen
nach Framework-Auslieferung und offizieller Abhängigkeitsintegration. Keine
weitere Connector-Lastmatrix und keine MRTS-Arbeit. Eine zusätzliche archivierte
Treiberteilmenge mit 54 Methoden hat auf offizieller Basis und Kandidat denselben
einen Fehler und sechs Ausnahmen: veraltete Erwartungen an P2-Projektion und
Quellenalias. Sie bleibt nicht bestanden und ersetzt keine gezielten positiven
Regressions- oder nativen Belege. Diese Änderung erweitert den Auftrag nicht um
diesen historischen Rückstand.

## Einschränkungen und Restrisiko

Ein später Abbruch kann bereits vollständig mit bekannter Länge ausgelieferte
Bytes nicht zurückholen. Für den außergewöhnlichen nativen Vorab-Headerpfad
entsteht kein neuer kanonischer Beleg. Die endgültige native Qualifikation
benötigt den offiziellen Framework-Pin und einen neuen vollständigen Lauf.

## Finaler Diff- und Review-Status

Nach ausdrücklicher Maintainerfreigabe als Framework-Draft-PR #4 veröffentlicht.
Die aktuelle headgebundene CI muss vor Integration bestehen. Kein Merge,
Release und keine Advisory-Veröffentlichung werden behauptet. Der zuvor separat
vorbereitete Reader-Flush-Patch bleibt ausgeschlossen.
