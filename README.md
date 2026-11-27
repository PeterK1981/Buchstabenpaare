# Buchstabenpaare

Welche Buchstaben stehen in einem deutschen Text nebeneinander? Dieses Datenprojekt zählt Buchstabenverbindungen und macht ihre Häufigkeit in Netzwerk- und Chord-Diagrammen sichtbar. Eine Gesamtgrafik zeigt alle Buchstabenpaare; zwei ergänzende Teilansichten zeigen Vokalpaare und Konsonantenpaare getrennt. Dunkler Hintergrund und Farbverläufe zwischen den beteiligten Buchstaben verbinden die Darstellungen gestalterisch.

Analyse und Abbildungen: **Peter Keller**. Die gezeigte Auswertung basiert auf einer lokal eingelesenen Textfassung von Thomas Manns *Buddenbrooks*. Sie beschreibt diesen Text, nicht die deutsche Sprache insgesamt.

## Abbildungen

### Gesamtverbindungen

![Alle Buchstabenpaare in Buddenbrooks](exports/buchstabennetz_Buddenbrooks_folge_kreis_segmentgruppen_dark.png)

[Gesamtgrafik als SVG herunterladen](exports/buchstabennetz_Buddenbrooks_folge_kreis_segmentgruppen_dark.svg)

Die Übersicht enthält alle beobachteten Buchstabenpaare, einschließlich gemischter Vokal–Konsonant-Verbindungen und Doppelbuchstaben. Die Gegenrichtungen sind jeweils zusammengefasst.

### Teilansichten: Vokal- und Konsonantenpaare

Als ergänzende *Small Multiples* vertiefen die beiden Ansichten jeweils eine Teilmenge derselben Untersuchung. Sie sind separat skaliert: Bandbreiten lassen sich nicht unmittelbar zwischen den beiden Grafiken vergleichen.

| Vokalpaare · Intervokal | Konsonantenpaare · Interkonsonant |
| --- | --- |
| ![Vokalpaare in Buddenbrooks](exports/buchstabennetz_Buddenbrooks_folge_intervokal_dark.png) | ![Konsonantenpaare in Buddenbrooks](exports/buchstabennetz_Buddenbrooks_folge_interkonsonant_dark.png) |
| [PNG öffnen](exports/buchstabennetz_Buddenbrooks_folge_intervokal_dark.png) · [SVG herunterladen](exports/buchstabennetz_Buddenbrooks_folge_intervokal_dark.svg) | [PNG öffnen](exports/buchstabennetz_Buddenbrooks_folge_interkonsonant_dark.png) · [SVG herunterladen](exports/buchstabennetz_Buddenbrooks_folge_interkonsonant_dark.svg) |

## Die Diagramme lesen

Die Gesamtgrafik zeigt auch Doppelbuchstaben als innere Bänder und verwendet eine gemeinsame Winkelskala für die Bandanschlüsse. Die folgenden Hinweise zu voller Segmentnutzung, Außenbögen und Top 3 beziehen sich auf die beiden weiterentwickelten Teilansichten.

- **Segmente:** Jeder Buchstabe hat ein eigenes Segment. Die Buchstaben stehen im Segment; die Konsonanten sind zusätzlich in grobe Gruppen eingeordnet. Diese Anordnung aggregiert keine Buchstaben. Die Einteilung ist eine Darstellungshilfe, keine phonetische Transkription: Ein Buchstabe kann je nach Wort unterschiedliche Laute repräsentieren.
- **Innere Bänder:** Verbindungen zwischen unterschiedlichen Buchstaben. Gegenrichtungen werden addiert, etwa `ch + hc`. Der Farbverlauf verbindet die Segmentfarben und zeigt keine Richtung an.
- **Volle Segmentnutzung:** Die inneren Anschlüsse füllen das jeweilige Segment aus. Ihre Breiten sind innerhalb dieses Segments proportional zur Häufigkeit, nachdem Doppelbuchstaben herausgenommen wurden. Dadurch können die beiden Enden desselben Bandes unterschiedlich breit sein; sie haben keine gemeinsame globale Winkelskala.
- **Äußere Bögen:** Doppelbuchstaben wie `ee`, `ll` oder `nn`. Sie bleiben in den Daten enthalten, reservieren aber keine inneren Anschlussflächen. Die Anschlussbreite der äußeren Bögen folgt der Häufigkeit, begrenzt durch den verfügbaren Segmentplatz.
- **Segmentgrößen:** Grundlage ist die Beteiligung an allen Paaren einschließlich Doppelbuchstaben. Doppelbuchstaben besitzen zwei Enden am selben Segment. Ein Mindestwinkel von 3,3° hält seltene Buchstaben lesbar; Segmentgrößen sind deshalb nicht durchgehend exakt proportional.
- **Farben:** Farbfamilien unterstützen die Gruppierung; Abstufungen folgen dem Häufigkeitsrang innerhalb der Gruppe. Die Farbe ist keine zusätzliche Richtungskodierung.
- **Top 3:** Die drei häufigsten Paare ohne Doppelbuchstaben, ausgewählt nach der Summe beider Leserichtungen. Angegeben sind Anzahl und Anteil jeder Richtung innerhalb des jeweiligen Paares. Diese Annotation erscheint nur im Folgemodus.

Vokale sind `a e i o u ä ö ü`. Die übrigen Buchstaben, einschließlich `y`, zählen hier als Konsonanten. Gefiltert werden bereits gezählte Paare: Beide Enden müssen zur jeweiligen Auswahl gehören. Das Entfernen anderer Buchstaben erzeugt keine neuen Nachbarschaften.

## Installation und Start

Benötigt werden Python und die Pakete aus `requirements.txt`. Die Entwicklung und Prüfung erfolgte mit Python 3.12.

```bash
python -m venv .venv
```

Umgebung aktivieren:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Danach im Projektordner:

```bash
python -m pip install -r requirements.txt
python -m jupyter lab Buchstabennetz.ipynb
```

Im Notebook die Einstellungen in Abschnitt 1 anpassen und anschließend die Zellen von oben nach unten ausführen. Der Dateiname `Buchstabennetz.ipynb` und die bisherigen Exportnamen bleiben aus Gründen der Kompatibilität erhalten.

### Eigene Textdatei

Das Notebook ist aktuell für `data/Buddenbrooks.txt` konfiguriert. Diese lokale Datei wird durch `.gitignore` vom Git-Import ausgenommen. Für einen sofort nutzbaren Probelauf die mitgelieferte kurze Beispieldatei wählen:

```python
QUELLE = 'datei'
DATEI = DATA / 'beispiel.txt'
ENCODING = 'utf-8-sig'
MODUS = 'folge'
```

Für andere Texte eine `.txt`-Datei in `data/` ablegen und `DATEI` entsprechend setzen. Für die abgebildete Buddenbrooks-Auswertung wird dieselbe lokale Textfassung benötigt; andere Ausgaben oder Bereinigungen können abweichende Zahlen liefern.

### Project Gutenberg

Alternativ kann das Notebook einen Text von Project Gutenberg laden, zum Beispiel E-Book 2407 (*Die Leiden des jungen Werther – Band 1*):

```python
QUELLE = 'gutenberg'
GUTENBERG_ID = 2407
MODUS = 'folge'
DEMO_BEI_NETZFEHLER = False
```

Downloads werden in `data/` zwischengespeichert. Nur beim ersten Abruf ist Internetzugang nötig. Für die Analyse werden vorhandene Gutenberg-START/END-Rahmen entfernt. Mit `DEMO_BEI_NETZFEHLER = True` kann bei einem Downloadfehler ausdrücklich auf den Demotext zurückgegriffen werden. Project Gutenberg unter `gutenberg.org` ist nicht das separate Projekt Gutenberg-DE. Die lokale Buddenbrooks-Datei wird hier nicht als Gutenberg-Download ausgewiesen.

## Methodik

Der Text wird Unicode-normalisiert und kleingeschrieben. Das Alphabet umfasst `a–z`, `ä`, `ö`, `ü` und `ß`. Leerzeichen, Satzzeichen, Zahlen und andere Zeichen trennen Wörter: Es werden keine Übergänge über Wortgrenzen gezählt. Historische Schreibweisen bleiben erhalten; Trennungen am Zeilenende werden nicht automatisch repariert.

Zwei Zählweisen stehen zur Verfügung:

| Modus | Bedeutung | Beispiel `anna` |
| --- | --- | --- |
| `folge` | Gerichtete direkte Nachbarn innerhalb eines Wortes | `a→n`, `n→n`, `n→a` |
| `wort` | Jedes unterschiedliche Buchstabenpaar einmal pro Wortvorkommen, ohne Richtung | `a–n` |

Die finalen Infografiken verwenden `folge`. Im Modus `wort` gibt es weder Doppelbuchstaben-Paare noch eine Leserichtungsannotation. Wiederholte Wortvorkommen zählen erneut.

Die Gewichte sind beobachtete Häufigkeiten, keine um Einzelhäufigkeiten bereinigten Assoziationsmaße. Editorische Bestandteile der eingelesenen Textfassung können mitgezählt werden. Eine Clusteranalyse ist nicht Teil des Projekts.

## Projektstruktur

```text
Buchstabennetz/
├── Buchstabennetz.ipynb       # Analyse und alle Darstellungsvarianten
├── chord_segmentgruppen.py   # Einzelbuchstaben, Dark Theme, beide Teilnetze
├── chord_diagramm.py          # Frühere vollständige Chord-Variante
├── chord_gruppiert.py         # Variante mit aggregierten Gruppen
├── data/                     # Lokale Texte; beispiel.txt ist mitgeliefert
├── exports/                  # Abbildungen, Tabellen und Metadaten
├── requirements.txt
├── verify_*.py               # Ausführungsprüfungen
└── create_*/add_*/append_*.py # Hilfsskripte aus der Notebook-Entwicklung
```

Die früheren Diagrammvarianten bleiben als Entwicklungsschritte im Notebook erhalten. `create_notebook.py` ist ein ursprünglicher Generator und sollte nicht zum Aktualisieren des weiterentwickelten Notebooks ausgeführt werden. Für die normale Nutzung genügt das vorhandene Notebook.

## Exporte und Prüfung

Die beiden finalen Ansichten erzeugen jeweils:

- `.png`: Abbildung mit 220 dpi.
- `.svg`: Vektorsegmente und Schrift mit eingebetteten Rasterflächen für die Farbverläufe; keine vollständig vektorbasierte Datei.
- `_baender.csv`: Alle Paare, Häufigkeiten und Darstellungsart (Innenband oder Außenbogen).
- `_metadaten.json`: Zählungen, Farben, Gruppierung, Darstellungsparameter und Top-3-Leserichtungen.

Dateinamen folgen dem Schema `buchstabennetz_<Textname>_<Modus>_intervokal_dark` beziehungsweise `_interkonsonant_dark`. Bei erneutem Ausführen werden die zugehörigen Exporte aktualisiert.

Nur die finalen Teilnetze neu ausführen, ohne die früheren Grafikzellen neu zu rendern:

```bash
python verify_segment_groups.py --teilnetze
```

Optional mit `--vokale` oder `--konsonanten` auf eine Ansicht beschränken. Das Skript lädt und zählt den aktuell im Notebook konfigurierten Text, aktualisiert die betroffenen Notebook-Ausgaben und exportiert die Abbildungen. Es benötigt einen verfügbaren `python3`-Jupyter-Kernel. Der Renderer prüft unter anderem Gewichtssummen und die vollständige Belegung der inneren Segmentanschlüsse.

## Quellen und Veröffentlichung

### Herkunft der Untersuchungszahlen

**Die Zahlen dieser Untersuchung wurden aus der lokal bereitgestellten Volltextdatei `data/Buddenbrooks.txt` berechnet:** Thomas Mann, *Buddenbrooks. Verfall einer Familie*. Sie stammen weder aus dem Demotext noch aus dem optionalen Gutenberg-Beispiel. Der Kopf der verwendeten Datei nennt die Deutsche Buch-Gemeinschaft GmbH, Berlin, und einen Copyright-Vermerk von 1909 für S. Fischer Verlag. Die genaue Download-Adresse dieser Textfassung ist nicht dokumentiert.

Das Notebook liest diese Datei ein, bereinigt sie wie im Abschnitt „Methodik“ beschrieben und zählt im Modus `folge` unmittelbar benachbarte Buchstaben innerhalb der erkannten Wörter. Aus diesen Zählungen entstehen die Diagramme und ihre Top-3-Annotationen:

| Auswertung | Gezählt: direkte Nachbarschaften | Unterschiedliche Paare nach Zusammenfassung der Gegenrichtungen |
| --- | ---: | ---: |
| Alle Buchstaben | 1.002.944 | 393 |
| Vokal–Vokal | 61.969 | 25 |
| Konsonant–Konsonant | 241.270 | 201 |

Die Teilmengen enthalten jeweils auch Doppelbuchstaben. Gemischte Vokal–Konsonant-Paare sind in den beiden Teilgrafiken nicht enthalten. Die Zahlen gelten für diese konkrete Textdatei und die dokumentierte Verarbeitung, nicht pauschal für jede Ausgabe des Romans. Alle Paarhäufigkeiten sind in den exportierten CSV-Dateien nachvollziehbar; die Richtungshäufigkeiten der Top 3 stehen zusätzlich in den JSON-Metadaten.

Zur eindeutigen Identifikation der verwendeten Volltextdatei, SHA-256:

```text
0789baf8a7e1592a7f484748cde794832f7a0b934b58ff0181422bf9d037d546
```

Der Volltext bleibt vorerst lokal: `.gitignore` schließt `data/*` aus und nimmt nur `data/beispiel.txt` davon aus. Das Repository enthält damit die Untersuchungsergebnisse, aber nicht die Buddenbrooks-Eingabedatei. Für eine identische Neuberechnung wird diese Textfassung benötigt. Die Abbildungen nennen Thomas Manns *Buddenbrooks* als Textquelle und Peter Keller als Urheber der Abbildungen.

Es wurde noch keine Lizenz für Code und Abbildungen festgelegt. Textquellen besitzen unabhängig davon ihre eigenen Nutzungsbedingungen.
