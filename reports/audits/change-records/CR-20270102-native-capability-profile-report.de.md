# Änderungsnachweis: nativer Capability-Profilbericht

**Sprache:** [English](CR-20270102-native-capability-profile-report.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270102-native-capability-profile-report |
| UTC-Datum | 2027-01-02 |
| Framework-Basisrevision | `e026842a01287ddeb49587f5f4e30d164a018c78` |

## Motivation und Problemstellung

Der optionale Capability-Bericht vergleicht Full-Lifecycle-Inventare mit allgemeinen Deklarationen und weist gültige native Profilmetadaten und Capability-Auswahlen ab.

## Betroffene Komponenten und Sicherheitsgrenzen

Nur Framework-Berichtsleser und Offline-Tests. Connector-Code, Laufzeit-Produzenten, Katalogauswahl, kanonische Belege, Herkunftsprüfungen, Isolation und MRTS bleiben unverändert. Parent-Gitlink: update_required durch den offiziellen Updater.

## Akzeptanzkriterien

Das aktuell ausgewählte Profil rekonstruieren, sein gesamtes Inventar vergleichen, validate-all und die exakte aktuelle Herkunft beibehalten, falsche Profile und Inventaränderungen abweisen und negative Quellzustände niemals aufwerten. Ursprüngliche Zustände und Rohbytes erhalten.

## Untersuchte Alternativen

Alleiniges Vertrauen in das Inventar würde den unabhängigen Quellvergleich verlieren. Ein Vergleich allein mit dem allgemeinen Manifest weist den gepflegten Overlay ab. Veränderte kanonische Belege oder eine Aufwertung der Pufferunterstützung würden das Ergebnis verfälschen.

## Implementierungsentscheidung

Den wirksamen Vertrag mit dem bestehenden Quell-Resolver neu aufbauen, übereinstimmende Ergebnis-/Manifest-Profile und vollständige Inventargleichheit verlangen, danach den unveränderten vollständigen kanonischen Validator verwenden. Akzeptierte ältere Profilbeobachtungen separat abgrenzen; negative allgemeine Capabilities bleiben negativ und werden nicht aufgewertet. Eine direkte allgemeine Aufwertung negativer Zustände bleibt ein Fehler. Der Sonar-Nachtrag trennt den Profilabgleich in eine eigene Hilfsfunktion; eine zusätzliche Gegenprobe weist widersprüchliche interne Profilkennungen ab.

## Geänderte Dateien und Tests

Capability-Berichtsleser, fünf gezielte Regressionsmethoden, zweisprachiger Testleitfaden und Change Record sowie generierte Spezialisten-Metadaten. Standard-Testauswahl, Host-Runner, Produktquellen und Workflow-Gates bleiben unverändert.

## Befehle und Ergebnisse

| Prüfung | Ergebnis | Umfang |
| --- | --- | --- |
| Ursprünglicher Capability-Bericht | FAIL | Private Ausgangsprüfung erhalten |
| Erste gezielte Leserprüfung | 10/11 Methoden PASS, ein Fehler | Erhalten; erkannte versuchte Aufwertung eines negativen Zustands |
| Korrigierte gezielte Leserprüfung | 11/11 Methoden PASS | Fünf neue und sechs bestehende Regressionsmethoden |
| Vollständiger Leser auf unveränderten Belegen des aktuellen Tupels | PASS; 1440 ursprüngliche Belegdateien unverändert | Keine erneute Hostausführung |

Repository-Dokumentation, Metadaten, vollständiger lokaler Lint und der exakte Acht-Dateien-Übergabescanner bestehen für `6e3734b`. Die gehostete Sonar-Analyse dieses Heads besteht mit einer Komplexitätswarnung. Der Nachtrag erhält gezielte lokale Prüfungen; vollständiger Lint und Sonar am endgültigen Head bleiben erforderliche CI-Gates.

## Sicherheitsauswirkung

Dies ist eine Korrektur der ablehnenden Berichtskompatibilität, keine festgestellte Produktschwachstelle. Prüfbedingungen, Zugangsdaten, Berechtigungen, Quelldeklarationen und Sicherheitseinstellungen werden nicht verändert. Sämtliche ursprünglichen Validierungsebenen bleiben erforderlich.

## Dokumentation und Runtime-Evidenz

Der zweisprachige Testleitfaden dokumentiert profilbezogene Beobachtungen und nicht aufgewertete negative Quellzustände. Bestehende private kanonische Pakete behalten ihre ursprünglichen Quell-/Laufidentitäten. Erneutes Lesen belegt keinen frischen Lauf an einer neuen Framework-Revision. Advisory und Rohbelege bleiben privat.

## Nicht ausgeführte Prüfungen

Diese Leserkorrektur umfasst keine neue Lastkampagne, Produktverhaltensprüfung, Protokollkampagne, tiefe Sicherheitsprüfung oder Bereitstellung. CI am aktuellen Head und freigegebene Integration bleiben getrennte Übergabeanforderungen.

## Einschränkungen und Restrisiko

Der ältere Profilname response_body_buffered kann Body-Verfügbarkeit meinen, die allgemeine Deklaration dagegen den Common-BUFFERED-Modus. Der Bericht erhält diese Trennung und leitet aus ausgewählten bestandenen Fällen keinen PASS des Gesamtkatalogs ab. Künftige Profiländerungen benötigen eine eigene Prüfung.

## Finaler Diff- und Review-Status

In einem eigenen Framework-Worktree vorbereitet. Parent-Quellen und Pins bleiben unverändert. Die endgültigen Bytes benötigen lokale Validierung und CI am exakten Head vor der Integration. Kein direkter Master-Push, Force-Push, administrativer Bypass oder implizite Mergefreigabe.
