# Change Record: CR-20261230-nginx-streaming-contract

**Sprache:** [English](CR-20261230-nginx-streaming-contract.md) | Deutsch


## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20261230-nginx-streaming-contract |
| Datum (UTC) | 2026-12-30 |
| Basis-Revision | `447c30be2f1371f5efd098aa299985142881ab1e` |

Framework-Unterstützung für den ausgewählten NGINX-Streaming-Vertrag.

## Motivation und Problemstellung

Der ausgewählte Parent-NGINX-Vertrag ersetzt zusätzliche Antwort-Rückhaltung durch native Hostreihenfolge. Bisherige feste Quellformen und Spezial-Fixtures verlangen sonst veraltete Hold-Felder, eine streaming_only-Option und vorgezogenes EOS nach Content-Length.

## Betroffene Komponenten und Sicherheitsgrenzen

Framework-eigene NGINX-Quellprüfung, kontrollierte C-Fixtures und Konfigurationsdokumentations-Renderer. Parent-Produktänderungen, Gitlinks und MRTS liegen außerhalb dieses Commits.

## Akzeptanzkriterien

Ausgewähltes Verhalten und aktuelle Quellen abgleichen, legitime Kontrollen und Nachweisklassen erhalten, andere Hosts sowie Repository-Grenzen schützen und beide Dokumentationssprachen samt generierten Dateien aktuell halten. Keine Runtime-Promotion ohne den tatsächlich passenden aktuellen Lauf.

## Untersuchte Alternativen

Ein Ersatz aller Host-Hold-Verträge würde fremde Connectoren verändern. Beliebige fehlende Funktionen zu akzeptieren würde die Quellprüfung schwächen. Den historischen festen Vertrag erhalten und nur die vollständig geprüfte NGINX-Streaming-Form ergänzen.

## Implementierungsentscheidung

Neben dem historischen begrenzten Hold-Pfad einen ausdrücklich vollständigen Streaming-Dispatch-Vertrag zulassen. Deklarierten nativen Reihenfolgevertrag, sämtliche geprüften Funktionen und Abwesenheit veralteter Hold-/Konfigurationsfelder verlangen. Header-/Mapper-/Encoding-/Dateiprüfungen erhalten. Vorzeitiges EOS, Finalisierung nach Headerfreigabe, erneutes Caching und verschluckte Header durch kontrollierte Quellmutationen zurückweisen. Tatsächliche C-Orchestrierungs-Fixtures und Kontextgrenzen für Antwortphasen aktualisieren. Generierte Dokumentation wählt neue NGINX-Semantik ohne Änderungen der anderen Hosts. Defaultauswahl bleibt 66 Selektoren / 100 expandierte Fälle; Spezialdefinitionen bleiben On-demand.

## Geänderte Dateien und Tests

Geändert werden der strenge NGINX-Adoption-Prüfer, der gemeinsame C-Quellvertragshelfer, zwei Quell-/Runner-Verträge, vier kompilierte Orchestrierungs-Fixtures und der Konfigurationsdokumentationsgenerator. Bestehende Inventarbindung und Spezialtestarchiv werden regeneriert. Dieses gepaarte Framework-Change-Record ist der einzige zusätzliche Bericht. Parent-Dokumentation wird getrennt generiert/verwaltet.


Die offizielle Inventarwartung aktualisiert nur einen vorhandenen Quellenbindungsdigest. Alle 66 Selektoren und 100 expandierten Fälle sind bytegenau unverändert; das Spezialtestarchiv wird regeneriert.

## Befehle und Ergebnisse

Vorhandene quellgebundene NGINX-configure/make-Einstiege, tatsächliche C-unittest-Fixtures, check-nginx-common-adoption.py, generate-connector-config-reference.py samt Prüfer und update-test-archive.py samt Check verwenden, soweit für den Scope zutreffend. Hostprüfer nutzen den vorhandenen Execution-Context-/Namespace-Preflight und eigene Loopback-Dienste. Vollständige Aufrufe, unveränderliche Quellen-/Binärdigests und Fehlläufe bleiben in privaten Laufbelegen. Die Liste beschreibt ausgeführte Operationen, nicht die Anwendung jedes Tools auf jeden Scope.

## Sicherheitsauswirkung

Keine Gates, Warnungen, Locks, Credential-Regeln, Branch Protection, Defaultauswahl oder Protokollbeweise werden deaktiviert. Eine neue akzeptierte feste Quellform ist kein allgemeiner Bypass. Die Quellregression umfasst legitime Fälle und abgelehnte Mutationen. Parent-Integration benötigt das getrennt geprüfte Framework und den offiziellen Submodul-Updater.

## Dokumentation und Runtime-Evidenz

Vier geänderte Regressionsmodule bestehen mit 62 Methoden auf den tatsächlichen privaten Parent-Quellen. Drei ausgewählte Quell-/Manifestverträge und der strenge Adoption-Prüfer bestehen. Framework-Archivgenerator samt Check sowie Parent-Konfigurationsgenerator samt Check bestehen. Kontrollierte Kooperationsstellen sind kein tatsächlicher Hosttransport; unabhängige Parent-H1/H2/H3-Belege bleiben getrennt. Spätere reine Record- und Mutationsänderungen benötigen ihre abschließenden Prüfungen.


Die zusätzliche gezielte Mutationsmethode weist alle vier geänderten nativen Dispatch-Formen zurück. Alle 22 Methoden der bestehenden Upstream-Quellvertragsklasse bestehen, einschließlich des geschützten späten nativen Off-Pfads und der Statusausgabe vor Header-Commit. Ruff besteht für die zehn geänderten Pythondateien. Inventarbindung, Archivgenerierung/-prüfung und abschließender begrenzter Framework-Secrets-Scan bestehen. Über die getrennten Pakete bestehen drei begrenzte Secrets-Scans ohne Fund. Alle vier Framework-eigenen Dokumentationsprüfer bestehen. Frühere Versuche mit falschem Kontext oder überholter Quellform bleiben als fehlgeschlagene Belege erhalten.

## Nicht ausgeführte Prüfungen

Kein zusätzlicher tiefer Sicherheitsaudit, keine Erweiterung der historischen Matrix, keine fremde Hostkampagne und keine MRTS-Arbeit. Abschließende begrenzte Dokumentations-/Secrets-Prüfungen werden vor Veröffentlichung im fortgeführten privaten Review-Beleg festgehalten.

## Einschränkungen und Restrisiko

Ein Framework-PASS promotet keine Parent-Runtime-Unterstützung. Öffentliche CI des exakten Heads und getrennte benannte Mergefreigabe fehlen. Der unabhängige private Reader-Flush-Folgepatch ist nicht enthalten. Historische Parent-Formen bleiben erhalten; fehlende neue Helfer alter Quellen werden nicht erfunden.


Öffentliche CI und Review für den exakten Head fehlen noch. Historische grüne Checks qualifizieren dieses private Paket nicht. Die verbindlichen Auslieferungsgates bleiben bestehen.

## Finaler Diff- und Review-Status

Lokaler privater Kandidat, beim Anlegen dieses Records noch nicht committed oder gepusht. Abschließende Diff-Prüfung, genaue Dateimanifeste und Quellenbelege bleiben separat erhalten. Kein öffentlicher PR oder Merge wird behauptet.


Private Maintainerprüfung. Dieser Record erlaubt keinen neuen öffentlichen Branch, keine Advisory-Veröffentlichung, keinen Merge und keinen Release. Der vorhandene öffentliche Release bleibt unverändert.

Der Maintainer hat am 2026-12-30 die Veröffentlichung dieses geprüften Pakets als getrennten Entwurfs-PR ausdrücklich freigegeben. Diese Freigabe erlaubt keinen Merge, keine Advisory-Veröffentlichung und keinen neuen Release. Zusätzliche Lastbelege werden getrennt gesammelt; spätere reine Ergebnisnachträge dürfen die geprüften Produktänderungen nicht erweitern.
