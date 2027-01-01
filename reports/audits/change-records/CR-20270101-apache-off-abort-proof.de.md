# Änderungsnachweis: Apache-Off-Abbruchereignis prüfen

**Sprache:** Deutsch | [English](CR-20270101-apache-off-abort-proof.md)

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-apache-off-abort-proof |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `f4437881f8b539a1892f92154a00518d5ae35d65` |
| Issue oder Pull Request | Im Pull Request dokumentiert |

## Motivation und Problemstellung

Der Apache-Smoke-Prüfer verwirft eine aktuelle Off-Entscheidung nach Beginn der
Antwort: Der native Connector protokolliert `abort_connection` mit dem Grund
`native_phase4_mode_off`. Der Prüfer akzeptiert diesen Grund bisher nur mit
`deny` und beendet daher die Prüfung vor dem vollständigen Client- und
Ereignisnachweis.

## Betroffene Komponenten und Sicherheitsgrenzen

Geändert werden die geschlossenen Ereignisbedingungen des Apache-Smoke-Prüfers
und der Artefaktprüfung sowie ihre Offline-Regressionen. URI, Regel, Transaktion, angeforderte Aktion, begonnene
Antwort, Ende des Datenstroms und Off-Modus müssen weiterhin übereinstimmen.
Transport- und Nutzbyteprüfungen bleiben eigenständige Anforderungen.

## Akzeptanzkriterien

Das aktuelle Abbruch-/Grund-Paar akzeptieren, beide bisherigen Paare erhalten
und `log_only` sowie einen fremden Grund ablehnen. Vor einem Host-Ergebnis muss
der ausgewählte Laufzeitnachweis vollständig bestehen. Die Standardauswahl und
alle anderen Prüfschranken bleiben erhalten.

## Untersuchte Alternativen

Beliebige Off-Ereignisse zu akzeptieren würde die ausdrückliche Bindung von
Aktion und Grund verlieren. Das native Ereignis für den alten Prüfer zu ändern
würde korrektes Produktverhalten wegen einer veralteten Testerwartung ändern.

## Implementierungsentscheidung

Genau ein zusätzliches Paar in beiden vorhandenen Bedingungen zulassen. Drei
Offline-Regressionen führen die tatsächliche Bedingung mit einem gültigen und
zwei ungültigen Ereignissen aus. Der bestehende Artefakttest erhält dasselbe
gültige Paar und zusätzliche Gegenprüfungen. Generierte Testmetadaten werden ausschließlich
mit den vorhandenen Generatoren aktualisiert.

## Geänderte Dateien und Tests

Der Apache-Shell-Prüfer und die Artefaktprüfung, ihre beiden Testmodule, generierte Testmetadaten und
dieser zweisprachige Nachweis. Parent-Connectorcode, MRTS und die Zulassung zur
Standardauswahl bleiben unverändert. Parent-Gitlink: nach Framework-Auslieferung
`update_required`; MRTS-Auswirkung: `default_read_only`.

## Befehle und Ergebnisse

| Befehl | Exitcode | Kurzergebnis | Lauf-ID oder freigegebener Evidenzpfad |
| --- | --- | --- | --- |
| Drei neue Ereignisregressionen vor der Korrektur | 1 | Das aktuelle gültige Paar scheitert; beide Gegenprüfungen bestehen | Private Auftragsnachweise |
| `python -P -m unittest -v modsecurity_connector_tests.test_apache_sync_proof modsecurity_connector_tests.test_apache_off_proof` | 0 | Alle 38 Methoden bestehen mit ausdrücklichem Parent-Kontext | Private Auftragsnachweise |

| Aktuelles Paar in der Artefaktprüfung vor der Korrektur | 1 | Das aktuelle Paar wird abgelehnt; bisherige und negative Fälle behalten ihr Ergebnis | Private Auftragsnachweise |
| Generatoren der Inventarbindung und des Archivs, danach Prüfmodi | 0 | Bestehende Zulassung erhalten; drei neue Spezialdefinitionen archiviert | Keine |
| `make check-documentation` | 0 | Sprachpaare, Links und generierte Zusammenfassungen bestehen | Keine |
| Redigierter Secret-Scan des Auslieferungsinhalts | 0 | Alle acht geänderten/neuen Dateien geprüft; kein Fund | Private Auftragsnachweise |
| `git diff --check` | 0 | Keine Leerraumfehler | Keine |

Der vollständige Apache-Lebenszykluslauf und die gehosteten Prüfungen werden
getrennt verfolgt; ausstehende Prüfungen werden nicht als erfolgreich dargestellt.

## Sicherheitsauswirkung

Korrigiert wird eine veraltete Testerwartung. Entscheidungen und Ereigniserzeugung
des Connectors, Berechtigungen, Zugangsdaten und Sicherheitskontrollen ändern sich
nicht.

## Dokumentation und Runtime-Evidenz

Dieser zweisprachige Nachweis erklärt die eng begrenzte Prüferkorrektur.
Unabhängige Client-Beobachtungen und die Quellenbindung bleiben verpflichtend.
Rohe Hostbelege bleiben privat.

## Nicht ausgeführte Prüfungen

Bei Erstellung des Nachweises stehen der vollständige Apache-Lebenszykluslauf
und die gehostete CI noch aus. Die neue Lasttestserie aller vier Connectoren und
die Release-Abnahme bleiben getrennte Aufgaben.

## Einschränkungen und Restrisiko

Offline-Prüferregressionen allein belegen weder Hostverhalten noch
Produktionstauglichkeit. Der vollständige Lauf muss weiterhin die bestehenden
Transport- und Identitätsprüfungen erfüllen.

## Finaler Diff- und Review-Status

Die Implementierung ergänzt ein geschlossenes Paar in beiden Prüfern, drei
Regressionen und weitere Fälle im bestehenden Artefakttest.
Abschließende Metadaten-, Laufzeit- und CI-Prüfungen werden im Pull Request verfolgt.
