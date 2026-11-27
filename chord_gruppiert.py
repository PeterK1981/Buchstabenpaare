"""Flächiges Chord-Diagramm aus allen beobachteten Buchstabenpaaren."""
from collections import Counter
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Wedge


def _zeichne_gruppen(tabelle, buchstaben, exports, dateistamm, quellname, modus, gruppen):
    # Klassisches ungerichtetes Chord: Gegenrichtungen addieren, nichts filtern.
    paare = Counter()
    for row in tabelle.itertuples():
        paare[tuple(sorted((row.quelle, row.ziel)))] += int(row.haeufigkeit)
    namen = sorted(buchstaben, key=lambda n: (-buchstaben[n], n))
    beteiligung = Counter()
    for (a, b), gewicht in paare.items():
        beteiligung[a] += gewicht
        beteiligung[b] += gewicht  # Selbstband hat zwei Enden im selben Segment.
    aktive = [n for n in namen if beteiligung[n] > 0]
    total = sum(paare.values())
    assert total == int(tabelle.haeufigkeit.sum())
    assert sum(beteiligung.values()) == 2 * total
    if not aktive:
        raise ValueError('Keine Verbindungen für das Chord-Diagramm.')
    rang = {n: i for i, n in enumerate(namen)}
    palette = ['#c45b28', '#247b92', '#7354a3', '#8eb6ab', '#9aa6bb', '#c1ac89', '#b49b9c', '#a6afa1']
    farben = dict(zip(gruppen, palette))
    luecke = np.deg2rad(2.5)
    faktor = (2*np.pi-len(aktive)*luecke)/(2*total)
    segmente, cursor = {}, {}
    winkel = np.pi/2
    for n in aktive:
        ende = winkel - beteiligung[n]*faktor
        segmente[n] = (winkel, ende)
        cursor[n] = winkel
        winkel = ende - luecke

    # Jedes Band bekommt an beiden Enden einen eigenen, gewichteten Ringabschnitt.
    slots = {}
    for n in aktive:
        anschluesse = []
        for (a, b), gewicht in paare.items():
            if a == n:
                anschluesse.append((b, (a, b), 0, gewicht))
            if b == n:
                anschluesse.append((a, (a, b), 1, gewicht))
        anschluesse.sort(key=lambda x: (rang[x[0]], x[2]))
        for _, paar, seite, gewicht in anschluesse:
            start = cursor[n]
            cursor[n] -= gewicht*faktor
            slots[paar, seite] = (start, cursor[n])
        assert np.isclose(cursor[n], segmente[n][1])

    fig, ax = plt.subplots(figsize=(17, 14))
    hintergrund = '#faf9f5'
    fig.patch.set_facecolor(hintergrund)
    ax.set_facecolor(hintergrund)
    ax.set_aspect('equal')
    ax.set_xlim(-1.50, 1.50)
    ax.set_ylim(-1.30, 1.30)
    radius = 0.985

    def punkt(winkel, r=radius):
        return np.array([r*np.cos(winkel), r*np.sin(winkel)])

    for (a, b), gewicht in sorted(paare.items(), key=lambda item: item[1]):
        a0, a1 = slots[(a, b), 0]
        b0, b1 = slots[(a, b), 1]
        # Zwei Randbögen und zwei kubische Bézierkurven bilden ein gefülltes Band.
        arc_a = [punkt(t) for t in np.linspace(a0, a1, max(3, int((a0-a1)*90)))]
        arc_b = [punkt(t) for t in np.linspace(b0, b1, max(3, int((b0-b1)*90)))]
        vertices = list(arc_a)
        codes = [Path.MOVETO] + [Path.LINETO]*(len(arc_a)-1)
        zug = 0.30 if a != b else 0.68
        vertices.extend([punkt(a1)*zug, punkt(b0)*zug, punkt(b0)])
        codes.extend([Path.CURVE4]*3)
        vertices.extend(arc_b[1:])
        codes.extend([Path.LINETO]*(len(arc_b)-1))
        vertices.extend([punkt(b1)*zug, punkt(a0)*zug, punkt(a0), punkt(a0)])
        codes.extend([Path.CURVE4]*3 + [Path.CLOSEPOLY])
        # Ruhige Palette: Bandfarbe nach dem häufigeren der beteiligten Buchstaben.
        farbe = farben[min((a, b), key=lambda n: rang[n])]
        ax.add_patch(PathPatch(Path(vertices, codes), facecolor=farbe,
                               edgecolor='none', alpha=0.55, zorder=1))
    for n, (start, ende) in segmente.items():
        ax.add_patch(Wedge((0, 0), 1.075, np.rad2deg(ende), np.rad2deg(start),
                           width=0.085, facecolor=farben[n], edgecolor='none', zorder=3))
        # Buchstaben entlang des Ringsegments setzen, auch auf gekrümmten Abschnitten.
        letters = gruppen[n]
        mitte = (start + ende) / 2
        platz = (start - ende) * 0.78
        schrift = min(15, max(9, platz * 290 / max(len(letters), 1)))
        winkel_letters = [mitte] if len(letters) == 1 else np.linspace(
            mitte + platz/2, mitte - platz/2, len(letters))
        textfarbe = '#17252b' if n in ('Übrige Vokale', 'Verschlusslaute', 'Reibelaute', 'Weitere Konsonanten') else 'white'
        for letter, theta in zip(letters, winkel_letters):
            rotation = np.rad2deg(theta) - 90
            while rotation < -90:
                rotation += 180
            while rotation > 90:
                rotation -= 180
            ax.text(*punkt(theta, 1.032), letter, ha='center', va='center',
                    fontsize=schrift, fontweight='bold', color=textfarbe,
                    rotation=rotation, rotation_mode='anchor', zorder=4)

    # Gruppennamen buchstabenweise auf einem konzentrischen Kreisbogen.
    # Oben läuft die Leserichtung im Uhrzeigersinn, unten entgegengesetzt.
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    font = FontProperties(family='DejaVu Sans', weight='bold', size=12)
    fig.subplots_adjust(top=0.85, bottom=0.12, left=0.10, right=0.90)
    fig.canvas.draw()
    pixel_pro_einheit = np.linalg.norm(ax.transData.transform((1, 0)) - ax.transData.transform((0, 0)))
    punkte_pro_einheit = pixel_pro_einheit * 72 / fig.dpi
    labels = [(n, (start+ende)/2) for n, (start, ende) in segmente.items() if len(gruppen[n]) > 1]
    for n, theta in labels:
        radius_label = 1.115
        breiten = [4.2 if ch == ' ' else TextPath((0, 0), ch, prop=font).get_extents().width + 1.2 for ch in n]
        winkelbreiten = np.array(breiten) / (punkte_pro_einheit * radius_label)
        richtung = -1 if np.sin(theta) >= 0 else 1
        position = -sum(winkelbreiten) / 2
        for ch, breite in zip(n, winkelbreiten):
            winkel = theta + richtung * (position + breite / 2)
            rotation = np.rad2deg(winkel) + (90 if richtung == 1 else -90)
            if ch != ' ':
                ax.text(*punkt(winkel, radius_label), ch, ha='center', va='center',
                        fontproperties=font, color='#37474f',
                        rotation=rotation, rotation_mode='anchor', zorder=5)
            position += breite
    ax.set_axis_off()
    fig.suptitle('Buchstabennetz', fontsize=25, fontweight='bold', y=0.96)
    fig.text(0.5, 0.915, f'{quellname} | {len(paare)} aggregierte Bänder | {total:,} Verbindungen',
             ha='center', fontsize=12)
    text = 'Direkte Folgen: Gegenrichtungen zusammengefasst' if modus == 'folge' else 'Gemeinsames Auftreten im Wort'
    fig.text(0.5, 0.885, f'{text} · alle beobachteten Verbindungen, einschließlich Verbindungen innerhalb der Gruppen',
             ha='center', fontsize=10, color='#555555')
    fig.text(0.5, 0.065, 'Bandbreite: gemeinsame Häufigkeit · Ringsegment: Summe der Bandenden',
             ha='center', fontsize=11, color='#555555')
    fig.text(0.5, 0.042, 'Bandfarbe: häufigeres Segment · Reihenfolge: summierte Buchstabenhäufigkeit, ab 12 Uhr im Uhrzeigersinn',
             ha='center', fontsize=11, color='#555555')
    fig.text(0.5, 0.018, 'Abbildung: Peter Keller',
             ha='center', fontsize=11, color='#555555')
    fig.subplots_adjust(top=0.85, bottom=0.12, left=0.10, right=0.90)
    for endung in ('png', 'svg'):
        ziel = exports / f'{dateistamm}_kreis_gruppiert.{endung}'
        fig.savefig(ziel, dpi=220, facecolor=hintergrund, bbox_inches='tight')
        print(ziel.name)
    import pandas as pd
    pd.DataFrame([{'gruppe_a': a, 'gruppe_b': b, 'haeufigkeit': w}
                  for (a, b), w in sorted(paare.items())]).to_csv(
                      exports / f'{dateistamm}_kreis_gruppiert_baender.csv', index=False, encoding='utf-8-sig')
    meta = {'darstellung': 'Chord mit flächigen Bändern', 'alle_verbindungen': True,
            'gegenrichtungen_addiert': modus == 'folge', 'selbstverbindungen_enthalten': True,
            'verbindungen_gesamt': total, 'baender': len(paare),
            'ringgewicht': dict(beteiligung), 'gruppen': gruppen, 'farben': farben,
            'abbildung': 'Peter Keller',
            'buchstaben_ohne_verbindungen': [n for n in namen if not beteiligung[n]]}
    (exports / f'{dateistamm}_kreis_gruppiert_metadaten.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    plt.show()
    return fig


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
