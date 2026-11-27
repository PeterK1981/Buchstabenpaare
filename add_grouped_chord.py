"""Erstellt die zusätzliche gruppierte Ansicht, ohne bestehende Renderer zu ändern."""
from pathlib import Path

root = Path(__file__).resolve().parent
if (root / 'chord_gruppiert.py').exists():
    raise SystemExit('chord_gruppiert.py existiert bereits. Den Renderer direkt bearbeiten; bestehende Gestaltung wird nicht überschrieben.')
source = (root / 'chord_diagramm.py').read_text(encoding='utf-8')
source = source.replace('def zeichne_chord(tabelle, buchstaben, exports, dateistamm, quellname, modus):',
    'def _zeichne_gruppen(tabelle, buchstaben, exports, dateistamm, quellname, modus, gruppen):')
source = source.replace("farben = {n: '#c45b28' if i < 3 else '#174552' for i, n in enumerate(namen)}",
    "palette = ['#c45b28', '#247b92', '#7354a3', '#8eb6ab', '#9aa6bb', '#c1ac89', '#b49b9c', '#a6afa1']\n    farben = dict(zip(gruppen, palette))")
source = source.replace('np.deg2rad(1.2)', 'np.deg2rad(2.5)')
source = source.replace("alpha=0.34", "alpha=0.55")
source = source.replace('figsize=(14, 14)', 'figsize=(17, 14)')
source = source.replace("fontsize=16,", "fontsize=12,")
source = source.replace("'Buchstabennetz · Chord-Diagramm'", "'Buchstabennetz · Gruppen und Einzelbuchstaben'")
source = source.replace('{len(paare)} Buchstabenpaare', '{len(paare)} aggregierte Bänder')
source = source.replace('einschließlich Doppelbuchstaben', 'einschließlich Verbindungen innerhalb der Gruppen')
source = source.replace("'Reihenfolge: Buchstabenhäufigkeit, ab 12 Uhr im Uhrzeigersinn · Orange: Top 3'",
    "'Bandfarbe: häufigeres Segment · Reihenfolge: summierte Buchstabenhäufigkeit, ab 12 Uhr im Uhrzeigersinn'")
source = source.replace('_kreis', '_kreis_gruppiert')
source = source.replace("'buchstabe_a': a, 'buchstabe_b': b", "'gruppe_a': a, 'gruppe_b': b")
source = source.replace("'ringgewicht': dict(beteiligung),", "'ringgewicht': dict(beteiligung), 'gruppen': gruppen, 'farben': farben,")
# Zusätzliche Legende mit der genauen Zuordnung.
source = source.replace('fig.subplots_adjust(top=0.85, bottom=0.10, left=0.03, right=0.97)',
    "fig.text(0.5, 0.018, ' · '.join(f'{g}: {letters}' for g, letters in gruppen.items() if len(letters) > 1),\n             ha='center', fontsize=9, color='#555555')\n    fig.subplots_adjust(top=0.85, bottom=0.12, left=0.10, right=0.90)")
source += '''

def zeichne_gruppiertes_chord(tabelle, buchstaben, exports, dateistamm, quellname, modus):
    """Feste acht Gruppen für den Vergleich verschiedener Texte; e/n/i bleiben einzeln."""
    import pandas as pd
    gruppen = {
        'e': 'e', 'n': 'n', 'i': 'i',
        'Übrige Vokale': 'aouäöü',
        'Verschlusslaute': 'bdgkpt',
        'Reibelaute': 'fsvwzß',
        'Weitere Konsonanten': 'hlmr',
        'Selten / mehrdeutig': 'cjqxy',
    }
    zuordnung = {b: gruppe for gruppe, letters in gruppen.items() for b in letters}
    assert len(zuordnung) == sum(len(letters) for letters in gruppen.values()) == 30
    fehlend = set(buchstaben) - set(zuordnung)
    if fehlend:
        raise ValueError(f'Buchstaben ohne Gruppenzuordnung: {fehlend}')
    gruppenhaeufigkeit = Counter()
    for b, n in buchstaben.items():
        gruppenhaeufigkeit[zuordnung[b]] += n
    aggregiert = Counter()
    for row in tabelle.itertuples():
        aggregiert[zuordnung[row.quelle], zuordnung[row.ziel]] += int(row.haeufigkeit)
    assert sum(aggregiert.values()) == int(tabelle.haeufigkeit.sum())
    assert sum(gruppenhaeufigkeit.values()) == sum(buchstaben.values())
    gruppentabelle = pd.DataFrame([
        {'quelle': a, 'ziel': b, 'haeufigkeit': n} for (a, b), n in aggregiert.items()
    ])
    pd.DataFrame([{'buchstabe': b, 'gruppe': g, 'haeufigkeit': buchstaben.get(b, 0)}
                  for b, g in zuordnung.items()]).to_csv(
        exports / f'{dateistamm}_kreis_gruppiert_zuordnung.csv', index=False, encoding='utf-8-sig')
    return _zeichne_gruppen(gruppentabelle, gruppenhaeufigkeit, exports,
                           dateistamm, quellname, modus, gruppen)
'''
(root / 'chord_gruppiert.py').write_text(source, encoding='utf-8')
