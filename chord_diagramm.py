"""Flächiges Chord-Diagramm aus allen beobachteten Buchstabenpaaren."""
from collections import Counter
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Wedge


def zeichne_chord(tabelle, buchstaben, exports, dateistamm, quellname, modus):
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
    from matplotlib.colors import LinearSegmentedColormap, to_hex
    orange = ['#a94713', '#dd782f', '#f3b36b']
    blau_petrol = LinearSegmentedColormap.from_list(
        'buchstaben_blau_petrol', ['#153c55', '#246583', '#348c9c', '#70b2b8', '#b2d8d2'])
    rest = namen[3:]
    farben = {n: orange[i] for i, n in enumerate(namen[:3])}
    farben.update({n: to_hex(blau_petrol(i / max(len(rest)-1, 1)))
                   for i, n in enumerate(rest)})
    luecke = np.deg2rad(1.2)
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

    fig, ax = plt.subplots(figsize=(14, 14))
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
        ax.add_patch(Wedge((0, 0), 1.035, np.rad2deg(ende), np.rad2deg(start),
                           width=0.045, facecolor=farben[n], edgecolor='none', zorder=3))

    # Seltene Buchstaben haben sehr schmale Segmente: Beschriftungen seitlich entzerren.
    labels = [(n, (start+ende)/2) for n, (start, ende) in segmente.items()]
    for seite in (-1, 1):
        gruppe = sorted([(n, t) for n, t in labels if (1 if np.cos(t) >= 0 else -1) == seite],
                        key=lambda item: np.sin(item[1]))
        if not gruppe:
            continue
        y = np.array([1.12*np.sin(t) for _, t in gruppe])
        mindestabstand = 0.085
        for i in range(1, len(y)):
            y[i] = max(y[i], y[i-1]+mindestabstand)
        y[-1] = min(y[-1], 1.18)
        for i in range(len(y)-2, -1, -1):
            y[i] = min(y[i], y[i+1]-mindestabstand)
        if y[0] < -1.18:
            y = np.linspace(-1.18, 1.18, len(gruppe))
        for (n, t), yy in zip(gruppe, y):
            p = punkt(t, 1.045)
            ax.plot([p[0], seite*1.19, seite*1.25], [p[1], yy, yy],
                    color='#a4aaa9', linewidth=0.65, zorder=2)
            ax.text(seite*1.28, yy, n, va='center',
                    ha='left' if seite > 0 else 'right', fontsize=16,
                    fontweight='bold', color='#37474f')
    ax.set_axis_off()
    fig.suptitle('Buchstabennetz · Chord-Diagramm', fontsize=25, fontweight='bold', y=0.96)
    fig.text(0.5, 0.915, f'{quellname} | {len(paare)} Buchstabenpaare | {total:,} Verbindungen',
             ha='center', fontsize=12)
    text = 'Direkte Folgen: Gegenrichtungen zusammengefasst' if modus == 'folge' else 'Gemeinsames Auftreten im Wort'
    fig.text(0.5, 0.885, f'{text} · alle beobachteten Verbindungen, einschließlich Doppelbuchstaben',
             ha='center', fontsize=10, color='#555555')
    fig.text(0.5, 0.065, 'Bandbreite: gemeinsame Häufigkeit · Ringsegment: Summe der Bandenden',
             ha='center', fontsize=11, color='#555555')
    fig.text(0.5, 0.042, 'Orange: Top 3 · Blau–Petrol: übrige Buchstaben · Je häufiger, desto dunkler (innerhalb der Palette)',
             ha='center', fontsize=11, color='#555555')
    fig.subplots_adjust(top=0.85, bottom=0.10, left=0.03, right=0.97)
    for endung in ('png', 'svg'):
        ziel = exports / f'{dateistamm}_kreis.{endung}'
        fig.savefig(ziel, dpi=220, facecolor=hintergrund, bbox_inches='tight')
        print(ziel.name)
    import pandas as pd
    pd.DataFrame([{'buchstabe_a': a, 'buchstabe_b': b, 'haeufigkeit': w}
                  for (a, b), w in sorted(paare.items())]).to_csv(
                      exports / f'{dateistamm}_kreis_baender.csv', index=False, encoding='utf-8-sig')
    meta = {'darstellung': 'Chord mit flächigen Bändern', 'alle_verbindungen': True,
            'gegenrichtungen_addiert': modus == 'folge', 'selbstverbindungen_enthalten': True,
            'verbindungen_gesamt': total, 'baender': len(paare),
            'ringgewicht': dict(beteiligung), 'farben': farben,
            'farbabstufung': 'nach Häufigkeitsrang, innerhalb jeder Palette von dunkel nach hell',
            'buchstaben_ohne_verbindungen': [n for n in namen if not beteiligung[n]]}
    (exports / f'{dateistamm}_kreis_metadaten.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    plt.show()
    return fig
