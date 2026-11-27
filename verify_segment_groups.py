"""Nur die zusätzliche Segmentgruppen-Ansicht ausführen und exportieren."""
from copy import deepcopy
from pathlib import Path
import nbformat
import sys
from nbclient import NotebookClient

root = Path(__file__).resolve().parent
path = root / 'Buchstabennetz.ipynb'
original = nbformat.read(path, as_version=4)
teilnetze = '--teilnetze' in sys.argv
indices = ([i for i, c in enumerate(original.cells) if c.cell_type == 'code' and 'auswahl=' in c.source]
           if teilnetze else [next(i for i, c in enumerate(original.cells) if c.cell_type == 'code' and 'fig_chord_dark =' in c.source)])
if '--vokale' in sys.argv:
    indices = [i for i in indices if "auswahl='vokale'" in original.cells[i].source]
if '--konsonanten' in sys.argv:
    indices = [i for i in indices if "auswahl='konsonanten'" in original.cells[i].source]
for variante in (('aktuell',) if teilnetze else ('aktuell', 'wort')):
    cells = deepcopy(original.cells[:8])
    if variante == 'wort':
        cells[3].source += "\nMODUS = 'wort'"
    cells.append(nbformat.v4.new_code_cell("dateistamm = f'buchstabennetz_{quellpfad.stem}_{MODUS}'"))
    cells.extend(deepcopy(original.cells[i]) for i in indices)
    nb = nbformat.v4.new_notebook(cells=cells, metadata=deepcopy(original.metadata))
    NotebookClient(nb, timeout=300, kernel_name='python3',
                   resources={'metadata': {'path': str(root)}}).execute()
    if variante == 'aktuell':
        for i, result in zip(indices, nb.cells[-len(indices):]):
            original.cells[i] = result
        nbformat.write(original, path)
    print(f'Segmentgruppen geprüft: {variante}', flush=True)
