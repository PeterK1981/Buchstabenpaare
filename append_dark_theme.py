"""Zusätzliche Notebook-Ansicht; bestehende Zellen bleiben unverändert."""
from pathlib import Path
import nbformat

root = Path(__file__).resolve().parent
path = root / 'Buchstabennetz.ipynb'
nb = nbformat.read(path, as_version=4)
heading = '## Ergänzung · Dark Theme'
assert not any(c.source.startswith(heading) for c in nb.cells)
md = heading + '''
Separate Nachtversion der Einzelbuchstaben-Ansicht mit Segmentgruppen. Tiefes Nachtblau, leuchtendes Orange, Türkis, Blau, Gold, Rosa und Violett orientieren sich farblich an kosmischen Wissenschaftsgrafiken von Kurzgesagt ([Farbreferenz](https://shop-us.kurzgesagt.org/collections/space-astronomy-posters)). Die Grafik verwendet eigene Gestaltung und dieselben Analysedaten.

Anordnung, Gruppierung, Segmentgrößen und Bandbreiten sind identisch zur hellen Variante. Alle Einzelverbindungen bleiben enthalten, die Bänder sind für den dunklen Hintergrund etwas deckender. Innerhalb jeder Farbfamilie sind häufigere Buchstaben dunkler und seltener vorkommende heller. Titel, Ringbeschriftung und Urheberzeile bleiben erhalten.

Export unter `_kreis_segmentgruppen_dark` als PNG/SVG sowie Bandtabelle und Metadaten. Die bisherigen Exportdateien werden nicht überschrieben.
'''
code = '''import sys
import importlib
if str(ROOT.resolve()) not in sys.path:
    sys.path.insert(0, str(ROOT.resolve()))
import chord_segmentgruppen
importlib.reload(chord_segmentgruppen)
fig_chord_dark = chord_segmentgruppen.zeichne_segmentgruppen(
    tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS, theme='dark')
'''
nb.cells.extend([nbformat.v4.new_markdown_cell(md), nbformat.v4.new_code_cell(code)])
nbformat.validate(nb)
nbformat.write(nb, path)

# Auch bei einer expliziten Neugenerierung des Notebooks die Ergänzung aufnehmen.
generator = root / 'create_notebook.py'
source = generator.read_text(encoding='utf-8')
marker = 'nb = nbf.v4.new_notebook'
source = source.replace(marker, f'md({md!r})\ncode({code!r})\n\n' + marker, 1)
generator.write_text(source, encoding='utf-8')
