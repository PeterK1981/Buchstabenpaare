"""Exportiert ausschließlich die Chord-Detailansicht und aktualisiert deren Notebook-Bild."""
from copy import deepcopy
from pathlib import Path
import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parent
path = root / 'Buchstabennetz.ipynb'
original = nbformat.read(path, as_version=4)
for variante in ('aktuell', 'wort'):
    cells = deepcopy(original.cells[:8])
    if variante == 'wort':
        cells[3].source += "\nMODUS = 'wort'"
    cells.append(nbformat.v4.new_code_cell("""import sys, importlib
if str(ROOT.resolve()) not in sys.path:
    sys.path.insert(0, str(ROOT.resolve()))
import chord_diagramm
importlib.reload(chord_diagramm)
dateistamm = f'buchstabennetz_{quellpfad.stem}_{MODUS}'
fig_kreis = chord_diagramm.zeichne_chord(tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS)
"""))
    nb = nbformat.v4.new_notebook(cells=cells, metadata=deepcopy(original.metadata))
    NotebookClient(nb, timeout=120, kernel_name='python3',
                   resources={'metadata': {'path': str(root)}}).execute()
    if variante == 'aktuell':
        bilder = [o for o in nb.cells[-1].outputs if 'image/png' in o.get('data', {})]
        bildpositionen = [i for i, o in enumerate(original.cells[13].outputs)
                         if 'image/png' in o.get('data', {})]
        if bilder and bildpositionen:
            original.cells[13].outputs[bildpositionen[-1]] = bilder[-1]
        nbformat.write(original, path)
    print(f'Einzelbuchstaben-Chord geprüft: {variante}', flush=True)
