from pathlib import Path
import nbformat

root = Path(__file__).resolve().parent
path = root / 'Buchstabennetz.ipynb'
nb = nbformat.read(path, as_version=4)
heading = '## Ergänzung · Einzelbuchstaben in Segmentgruppen'
assert not any(c.source.startswith(heading) for c in nb.cells)
nb.cells.extend([
    nbformat.v4.new_markdown_cell(heading + '''
Diese zusätzliche Ansicht gruppiert **nur die Anordnung der Segmente**. Jeder Buchstabe und jedes Buchstabenpaar bleiben separat. Gegenrichtungen werden wie in der bisherigen Chord-Detailansicht zu einem Band addiert; alle Verbindungen einschließlich Doppelbuchstaben bleiben enthalten.

Die festen Gruppen sind e/n/i, übrige Vokale (a/o/u/ä/ö/ü), Verschlusslaute (b/d/g/k/p/t), Reibelaute (f/s/v/w/z/ß), weitere Konsonanten (h/l/m/r) und seltene bzw. mehrdeutige Buchstaben (c/j/q/x/y). Dies ist eine pragmatische Schriftzeichen-Gruppierung, keine exakte Lautklassifikation. e/n/i bleiben für Textvergleiche als fester hervorgehobener Block erhalten.

Innerhalb jeder Gruppe sinkt die Buchstabenhäufigkeit im Uhrzeigersinn; die Farbfamilie verläuft von dunkel nach hell. Große Lücken (5°) trennen Gruppen, kleine Lücken (0,65°) Buchstaben. Buchstaben stehen im Ring, Gruppennamen folgen außen der Kreisform.

**Lesbarkeit:** Jeder aktive Buchstabe erhält mindestens 3,3° Segmentbreite. Segmentlängen sind dadurch nicht mehr exakt proportional. Die Bänder verwenden jedoch überall denselben Winkel pro gezähltem Übergang und bleiben exakt proportional; aufgeweitete Segmente haben freie Ränder neben den Bandenden. Häufige Bänder sind deckender als seltene. Buchstaben ohne Verbindung werden wie in der bisherigen Detailansicht nicht als Ringsegment gezeichnet.

Separate Exporte: `_kreis_segmentgruppen.png`, `.svg`, vollständige Bandtabelle und Metadaten. Die anderen Ansichten und ihre Exporte werden nicht ersetzt.
'''),
    nbformat.v4.new_code_cell('''import sys
import importlib
if str(ROOT.resolve()) not in sys.path:
    sys.path.insert(0, str(ROOT.resolve()))
import chord_segmentgruppen
importlib.reload(chord_segmentgruppen)
fig_segmentgruppen = chord_segmentgruppen.zeichne_segmentgruppen(
    tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS)
''')])
nbformat.validate(nb)
nbformat.write(nb, path)
