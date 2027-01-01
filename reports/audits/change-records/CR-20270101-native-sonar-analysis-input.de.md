# Change Record: aktuelle native Connector-Analysequelle

**Sprache:** [English](CR-20270101-native-sonar-analysis-input.md) | Deutsch

## Identität

| Feld | Wert |
| --- | --- |
| Change-ID | CR-20270101-native-sonar-analysis-input |
| UTC-Datum | 2027-01-01 |
| Framework-Basisrevision | `795b7e75c385dc567c4f95c407ebdeb9ad7d9548` |
| Issue oder Pull Request | Im Pull Request festgehalten |

## Motivation und Problemstellung

Die Analysevorbereitung des Framework-Masters lädt noch das frühere Connector-
Repository am Stand `e35695dd`. Dort fehlt ein HAProxy-Helfer, den die aktuelle
native Fixture-Rezeptur voraussetzt. Deshalb scheitert die Vorbereitung vor der
Prüfung des vorhandenen Automatic-Analysis-Quality-Gates. Das aktuelle native
Repository enthält diesen Helfer.

## Betroffene Komponenten und Sicherheitsgrenzen

Analyseworkflow und sein geschlossener Quellenvertrag. Quelle bleiben ein
ausdrückliches Repository und vollständiger Commit-SHA. Credential-Grenzen,
Kompilierung, Extraktorpflichten und exaktes Quality Gate bleiben verbindlich.

## Akzeptanzkriterien

Die Analysequelle kommt aus `Easton97-Jens/ModSecurity-native-c-cpp` am geprüften
Commit `bbd1c410366623999c4289774473ff198aca8f69`. Der Workflow-Vertrag akzeptiert
genau diese Quelle und lehnt bewegliche, fremde und ausgemusterte Quellen ab.

## Untersuchte Alternativen

Den benötigten HAProxy-Helfer optional zu machen, würde die falsche Analysequelle
verbergen. Ein beweglicher Branch würde die ausdrückliche Quellenidentität verlieren.

## Implementierungsentscheidung

Repository-URL und Revision im Workflow zusammen mit dem bestehenden geschlossenen
Validator ändern. Das ausgemusterte Repository ergänzt die vorhandenen negativen
Quellenkontrollen. Inventarbindungen und Archiv durch ihre Generatoren erneuern.

## Geänderte Dateien und Tests

Workflow, `check-github-actions-workflows.py`, bestehendes
`test_sonar_analysis_contract.py`, zwei generierte Metadatendateien und dieser
gepaarte Record. Standardfallauswahl und Produktcode sind unverändert.

## Befehle und Ergebnisse

| Befehl | Exit-Code | Kurzes Ergebnis | Run-ID oder zulässiger Evidenzpfad |
| --- | --- | --- | --- |
| `python -m unittest discover -s tests/security_regression -p test_sonar_analysis_contract.py -v` | 0 | Alle 21 Methoden bestehen, einschließlich Quellen-/Credential-Gegenkontrollen | None |
| `update-inventory-bindings.py --apply` | 0 | Bestehende Quellen-Digest-Felder aktualisiert | None |
| `update-test-archive.py` | 0 | Archiv neu erzeugt | None |
| `make check-documentation` | 0 | Gepaarte Records, Links und Dokumentationsverträge bestanden | None |
| Prüfmodi für Inventar und Archiv | 0 | Generierte Metadaten aktuell; Fallauswahl unverändert | None |
| Redigierter Secret-Scan des Lieferdiffs | 0 | Kein Fund in den vollständig geänderten/neuen Dateiinhalten | None |
| `git diff --check` | 0 | Keine Whitespace-Fehler | None |

Die Tests verwendeten die vorhandene gepinnte Python-3.15.3-Umgebung. Öffentliche
Kompilierung und exakte Head-CI stehen in den Pull-Request-Prüfungen.

## Sicherheitsauswirkung

Keine Connector-Security-Remediation. Die Quellenprüfungen bleiben geschlossen;
Rechte, Credentials, Analysemodus und Quality-Gate-Einstellungen ändern sich nicht.

## Dokumentation und Runtime-Evidenz

Dieser gepaarte Record beschreibt die CI-Korrektur. Der reine Framework-Patch
erzeugt keinen Host-Laufzeit- oder Lastnachweis.

## Nicht ausgeführte Prüfungen

Der vollständige öffentliche Analysejob lief lokal nicht; seine vorbereitete
Toolchain gehört zum bestehenden CI-Workflow. Die native Release-Abnahme ist separat.

## Einschränkungen und Restrisiko

Die feste Quelle ist ein geprüfter Snapshot; sie behauptet keine Analyse oder
Abnahme späterer nativer Commits.

## Finaler Diff- und Review-Status

Begrenzter Diff und Invarianten der generierten Auswahl sind geprüft. Lokale
Quellen- und Metadatenprüfungen bestehen; finale öffentliche Ergebnisse stehen im PR.
