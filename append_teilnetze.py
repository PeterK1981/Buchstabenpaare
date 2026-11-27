"""Zwei separate Teilnetz-Abbildungen ergänzen, bestehende Zellen erhalten."""
from pathlib import Path
import nbformat

path = Path(__file__).with_name('Buchstabennetz.ipynb')
nb = nbformat.read(path, as_version=4)
for auswahl, titel in [('vokale', 'Intervokal'), ('konsonanten', 'Interkonsonant')]:
    marker = f'## Ergänzung – {titel}'
    if any(c.cell_type == 'markdown' and c.source.startswith(marker) for c in nb.cells):
        continue
    nb.cells.append(nbformat.v4.new_markdown_cell(
        marker + '\n\nSeparate Dark-Theme-Abbildung mit Farbverläufen zwischen den Segmentfarben. '
        'Nur vorhandene Verbindungen mit beiden Enden in der gewählten Buchstabengruppe werden verwendet; '
        'der Text wird nicht vor dem Zählen gefiltert. Damit entstehen keine künstlichen Nachbarschaften. '
        'Vokale: a, e, i, o, u, ä, ö, ü. Die übrigen Buchstaben einschließlich y zählen hier orthografisch als Konsonanten. '
        'Gegenrichtungen werden weiterhin addiert, Selbstverbindungen bleiben enthalten. '
        'Farben und Häufigkeitsrang stammen aus der Gesamtgrafik; Segment- und Bandbreiten werden für dieses Teilnetz neu berechnet. '
        'Alle im Teilnetz beobachteten Paare werden dargestellt. '
        f'Export separat unter `_{titel.lower()}_dark` als PNG, SVG, Bandtabelle und Metadaten. '
        'Die SVG-Datei enthält eingebettete Farbverlaufsbilder und vektorbasierte Segmente und Schrift.'))
    nb.cells.append(nbformat.v4.new_code_cell(
        "import sys\nimport importlib\n"
        "if str(ROOT.resolve()) not in sys.path:\n    sys.path.insert(0, str(ROOT.resolve()))\n"
        "import chord_segmentgruppen\nimportlib.reload(chord_segmentgruppen)\n"
        "dateistamm_teilnetz = f'buchstabennetz_{quellpfad.stem}_{MODUS}'\n"
        f"fig_{titel.lower()} = chord_segmentgruppen.zeichne_segmentgruppen(\n"
        "    tabelle, buchstaben, EXPORTS, dateistamm_teilnetz, quellname, MODUS,\n"
        f"    theme='dark', farbverlauf=True, auswahl='{auswahl}')"))
nbformat.write(nb, path)
