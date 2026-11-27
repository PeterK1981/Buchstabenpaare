"""Flächiges Chord-Diagramm aus allen beobachteten Buchstabenpaaren."""
from collections import Counter
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Wedge


def zeichne_segmentgruppen(tabelle, buchstaben, exports, dateistamm, quellname, modus, theme='light', farbverlauf=None, auswahl=None):
    if theme not in {'light', 'dark'}:
        raise ValueError('theme muss light oder dark sein.')
    dunkel = theme == 'dark'
    if farbverlauf is None:
        farbverlauf = dunkel
    textfarbe = '#f3f3ff' if dunkel else '#37474f'
    nebenfarbe = '#b9c1dc' if dunkel else '#555555'
    export_suffix = '_kreis_segmentgruppen_dark' if dunkel else '_kreis_segmentgruppen'
    if auswahl not in {None, 'vokale', 'konsonanten'}:
        raise ValueError('auswahl muss None, vokale oder konsonanten sein.')
    aussen_schleifen = auswahl is not None
    ausgangssumme = int(tabelle.haeufigkeit.sum())
    if auswahl is not None:
        vokale = set('aeiouäöü')
        erlaubt = vokale if auswahl == 'vokale' else set('abcdefghijklmnopqrstuvwxyzäöüß') - vokale
        tabelle = tabelle.loc[tabelle.quelle.isin(erlaubt) & tabelle.ziel.isin(erlaubt)].copy()
        export_suffix = ('_intervokal' if auswahl == 'vokale' else '_interkonsonant') + ('_dark' if dunkel else '')
    # Klassisches ungerichtetes Chord: Gegenrichtungen addieren, nichts filtern.
    paare = Counter()
    for row in tabelle.itertuples():
        paare[tuple(sorted((row.quelle, row.ziel)))] += int(row.haeufigkeit)
    gruppen = {
        'Häufigste Buchstaben': 'eni',
        'Übrige Vokale': 'aouäöü',
        'Verschlusslaute': 'bdgkpt',
        'Reibelaute': 'fsvwzß',
        'Weitere Konsonanten': 'hlmr',
        'Selten / mehrdeutig': 'cjqxy',
    }
    if auswahl == 'konsonanten':
        gruppen['Häufigste Buchstaben'] = 'ei'
        gruppen['Weitere Konsonanten'] = 'hlmnr'
    zuordnung = {b: g for g, letters in gruppen.items() for b in letters}
    assert len(zuordnung) == 30
    if set(buchstaben) - set(zuordnung):
        raise ValueError('Buchstaben ohne Gruppenzuordnung.')
    namen = [n for letters in gruppen.values()
             for n in sorted(letters, key=lambda n: (-buchstaben.get(n, 0), n))
             if buchstaben.get(n, 0) > 0]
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
    haeufigkeitsrang = {n: i for i, n in enumerate(sorted(buchstaben, key=lambda n: (-buchstaben[n], n)))}
    rang = {n: i for i, n in enumerate(namen)}
    from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
    familien = {
        'Häufigste Buchstaben': ['#a94713', '#f3b36b'],
        'Übrige Vokale': ['#306b64', '#add0c4'],
        'Verschlusslaute': ['#345576', '#b4c6dc'],
        'Reibelaute': ['#8a6d38', '#ddcea9'],
        'Weitere Konsonanten': ['#765565', '#d1b5bd'],
        'Selten / mehrdeutig': ['#596a57', '#bfcbb5'],
    }
    if dunkel:
        familien = {
            'Häufigste Buchstaben': ['#f26b38', '#ffd18a'],
            'Übrige Vokale': ['#159dba', '#8df3d4'],
            'Verschlusslaute': ['#476ee8', '#adc9ff'],
            'Reibelaute': ['#d79931', '#ffe48a'],
            'Weitere Konsonanten': ['#b75ccc', '#ffb9de'],
            'Selten / mehrdeutig': ['#6551c8', '#b9a6ff'],
        }
    farben = {}
    for gruppe, familie in familien.items():
        members = [n for n in namen if zuordnung[n] == gruppe]
        cmap = LinearSegmentedColormap.from_list(gruppe, familie)
        farben.update({n: to_hex(cmap(i/max(len(members)-1, 1))) for i, n in enumerate(members)})
    kleine_luecke = np.deg2rad(0.65)
    grosse_luecke = np.deg2rad(5)
    minimum = np.deg2rad(3.3)
    luecken = {n: grosse_luecke if zuordnung[n] != zuordnung[aktive[(i+1)%len(aktive)]]
               else kleine_luecke for i, n in enumerate(aktive)}
    if auswahl == 'vokale':
        luecken = {n: grosse_luecke for n in aktive}
    verfuegbar = 2*np.pi - sum(luecken.values())
    assert len(aktive)*minimum < verfuegbar
    # Einheitlicher Winkel pro Übergang: Mindestbreiten erzeugen nur freie Ränder.
    # Dadurch bleiben die Bandenden über alle Segmente exakt proportional.
    unten, oben = 0.0, verfuegbar / (2*total)
    for _ in range(80):
        mitte = (unten+oben)/2
        bedarf = sum(max(minimum, beteiligung[n]*mitte) for n in aktive)
        if bedarf > verfuegbar:
            oben = mitte
        else:
            unten = mitte
    faktor = (unten+oben)/2
    segmente, cursor, polster = {}, {}, {}
    winkel = np.pi/2
    for n in aktive:
        breite = max(minimum, beteiligung[n]*faktor)
        ende = winkel - breite
        segmente[n] = (winkel, ende)
        polster[n] = (breite-beteiligung[n]*faktor)/2
        cursor[n] = winkel-polster[n]
        winkel = ende-luecken[n]
    assert np.isclose(winkel, np.pi/2-2*np.pi)

    # Jedes Band bekommt an beiden Enden einen eigenen, gewichteten Ringabschnitt.
    slots = {}
    for n in aktive:
        anschluesse = []
        for (a, b), gewicht in paare.items():
            if aussen_schleifen and a == b:
                continue
            if a == n:
                anschluesse.append((b, (a, b), 0, gewicht))
            if b == n:
                anschluesse.append((a, (a, b), 1, gewicht))
        anschluesse.sort(key=lambda x: (rang[x[0]], x[2]))
        if auswahl == 'vokale' and n in {'e', 'i'}:
            # e liegt im Uhrzeigersinn direkt vor i: e–i muss am Ende
            # von e und am Anfang von i unmittelbar an der Lücke liegen.
            anschluesse.sort(key=lambda x: (
                (1 if n == 'e' else -1) if x[1] == ('e', 'i') else 0))
            if n == 'i':
                # a folgt im Uhrzeigersinn auf i: a–i an den Schluss
                # des i-Segments legen, unmittelbar vor die Lücke zu a.
                anschluesse.sort(key=lambda x: x[1] == ('a', 'i'))
        anschlussfaktor = faktor
        if aussen_schleifen and anschluesse:
            polster[n] = 0.0
            cursor[n] = segmente[n][0]
            anschlussfaktor = (segmente[n][0]-segmente[n][1])/sum(x[3] for x in anschluesse)
        for _, paar, seite, gewicht in anschluesse:
            start = cursor[n]
            cursor[n] -= gewicht*anschlussfaktor
            slots[paar, seite] = (start, cursor[n])
        if anschluesse:
            assert np.isclose(cursor[n], segmente[n][1]+polster[n])
    if auswahl == 'vokale' and ('e', 'i') in paare:
        assert np.isclose(slots[('e', 'i'), 0][1], segmente['e'][1]+polster['e'])
        assert np.isclose(slots[('e', 'i'), 1][0], segmente['i'][0]-polster['i'])
    if auswahl == 'vokale' and ('a', 'i') in paare:
        assert np.isclose(slots[('a', 'i'), 1][1], segmente['i'][1]+polster['i'])

    fig, ax = plt.subplots(figsize=(14, 14))
    hintergrund = '#11142e' if dunkel else '#faf9f5'
    fig.patch.set_facecolor(hintergrund)
    ax.set_facecolor(hintergrund)
    ax.set_aspect('equal')
    ax.set_xlim(-1.50, 1.50)
    ax.set_ylim(-1.42, 1.42) if auswahl == 'konsonanten' else ax.set_ylim(-1.30, 1.30)
    radius = 0.985

    def punkt(winkel, r=radius):
        return np.array([r*np.cos(winkel), r*np.sin(winkel)])

    bandreihenfolge = sorted(paare.items(), key=lambda item: item[1])
    for (a, b), gewicht in bandreihenfolge:
        if aussen_schleifen and a == b:
            continue  # Doppelbuchstaben erhalten separate äußere Schleifen.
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
        deckung = (0.20 if dunkel else 0.18) + (0.58 if dunkel else 0.48)*np.sqrt(gewicht/max(paare.values()))
        if farbverlauf and a != b:
            # Ein zusammenhängendes Farbfeld verhindert Transparenznähte.
            # Die unveränderte Vektorkontur beschneidet den Verlauf exakt.
            start, ziel = punkt((a0+a1)/2), punkt((b0+b1)/2)
            richtung = ziel-start
            richtung /= np.linalg.norm(richtung)
            links = max(np.dot(p, richtung) for p in arc_a)
            rechts = min(np.dot(p, richtung) for p in arc_b)
            assert rechts > links
            kontur = Path(vertices, codes)
            box = kontur.get_extents()
            x = np.linspace(box.xmin, box.xmax, 256)
            y = np.linspace(box.ymin, box.ymax, 256)
            projektion = x[None, :]*richtung[0] + y[:, None]*richtung[1]
            anteil = np.clip((projektion-links)/(rechts-links), 0, 1)[..., None]
            rgb_a, rgb_b = np.array(to_rgb(farben[a])), np.array(to_rgb(farben[b]))
            verlaufsfarben = (1-anteil)*rgb_a + anteil*rgb_b
            bild = ax.imshow(verlaufsfarben, origin='lower',
                             extent=(box.xmin, box.xmax, box.ymin, box.ymax),
                             interpolation='bilinear', alpha=deckung, zorder=1)
            bild.set_clip_path(kontur, ax.transData)
        else:
            # Selbstverbindungen haben an beiden Enden dieselbe Farbe.
            farbe = farben[min((a, b), key=lambda n: haeufigkeitsrang[n])]
            ax.add_patch(PathPatch(Path(vertices, codes), facecolor=farbe,
                                   edgecolor='none', alpha=deckung, zorder=1))
    for n, (start, ende) in segmente.items():
        ax.add_patch(Wedge((0, 0), 1.075, np.rad2deg(ende), np.rad2deg(start),
                           width=0.085, facecolor=farben[n], edgecolor='none', zorder=3))
        theta = (start+ende)/2
        rotation = np.rad2deg(theta) % 180 - 90
        rgb = to_rgb(farben[n])
        helligkeit = sum(c*w for c, w in zip(rgb, (0.2126, 0.7152, 0.0722)))
        ax.text(*punkt(theta, 1.032), n, ha='center', va='center', fontsize=13,
                rotation=rotation, rotation_mode='anchor', fontweight='bold',
                color='#17252b' if helligkeit > 0.57 else 'white', zorder=4)
        if aussen_schleifen and paare.get((n, n), 0):
            # Zwei Anschlüsse an der Außenseite; keine inneren Slots reservieren.
            breite = min(paare[n, n]*faktor, (start-ende)*0.22)
            abstand = min(0.10, (start-ende)*0.40)
            a0, a1 = theta+abstand/2+breite, theta+abstand/2
            b0, b1 = theta-abstand/2, theta-abstand/2-breite
            arc_a = [punkt(w, 1.076) for w in np.linspace(a0, a1, 10)]
            arc_b = [punkt(w, 1.076) for w in np.linspace(b0, b1, 10)]
            vertices = arc_a + [punkt(a1, 1.28), punkt(b0, 1.28), arc_b[0]] + arc_b[1:]
            vertices += [punkt(b1, 1.28), punkt(a0, 1.28), arc_a[0], arc_a[0]]
            codes = [Path.MOVETO]+[Path.LINETO]*9+[Path.CURVE4]*3+[Path.LINETO]*9+[Path.CURVE4]*3+[Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(vertices, codes), facecolor=farben[n],
                                   edgecolor='none', alpha=0.85, zorder=2))

    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    richtungsannotation = auswahl is not None and modus == 'folge'
    fig.subplots_adjust(top=0.84, bottom=0.23 if richtungsannotation else 0.14, left=0.04, right=0.96)
    fig.canvas.draw()
    ppe = np.linalg.norm(ax.transData.transform((1, 0))-ax.transData.transform((0, 0)))*72/fig.dpi

    def bogen_text(text, theta, radius, span):
        size = 12
        font = FontProperties(family='DejaVu Sans', weight='bold', size=size)
        breiten = [4.2 if ch == ' ' else TextPath((0, 0), ch, prop=font).get_extents().width+1.2 for ch in text]
        # Text auf den Gruppenbogen begrenzen, einschließlich der halben Zwischenräume.
        size *= min(1, span*ppe*radius/sum(breiten))
        breiten = np.array(breiten)*(size/12)/(ppe*radius)
        font.set_size(size)
        richtung = -1 if np.sin(theta) >= 0 else 1
        lauf = -sum(breiten)/2
        for ch, breite in zip(text, breiten):
            w = theta+richtung*(lauf+breite/2)
            if ch != ' ':
                ax.text(*punkt(w, radius), ch, ha='center', va='center', fontproperties=font,
                        color=textfarbe, rotation=np.rad2deg(w)+(90 if richtung==1 else -90),
                        rotation_mode='anchor', zorder=5)
            lauf += breite

    for gruppe in gruppen:
        if auswahl == 'vokale':
            continue
        members = [n for n in aktive if zuordnung[n] == gruppe]
        if not members:
            continue
        start, ende = segmente[members[0]][0], segmente[members[-1]][1]
        theta = (start+ende)/2
        labelradius = 1.28 if auswahl == 'konsonanten' else 1.12
        if gruppe == 'Selten / mehrdeutig':
            bogen_text('Selten /', theta, labelradius+0.05 if np.sin(theta) >= 0 else labelradius, start-ende)
            bogen_text('mehrdeutig', theta, labelradius if np.sin(theta) >= 0 else labelradius+0.05, start-ende)
        else:
            bogen_text(gruppe, theta, labelradius, start-ende+grosse_luecke*0.5)
    ax.set_axis_off()
    fig.suptitle('Buchstabenpaare', fontsize=25, fontweight='bold', y=0.96, color=textfarbe if dunkel else 'black')
    auswahltitel = {'vokale': 'Intervokal', 'konsonanten': 'Interkonsonant', None: ''}[auswahl]
    fig.text(0.5, 0.915, auswahltitel,
             ha='center', fontsize=12, color=textfarbe if dunkel else 'black')
    text = 'Direkte Folgen: Gegenrichtungen zusammengefasst' if modus == 'folge' else 'Gemeinsames Auftreten im Wort'
    anordnung = 'Vokale einzeln angeordnet' if auswahl == 'vokale' else 'Einzelbuchstaben nach Gruppen angeordnet · keine Gruppenaggregation'
    fig.text(0.5, 0.885, f'{text} · {anordnung}',
             ha='center', fontsize=10, color=nebenfarbe)
    top3_richtungen = []
    if richtungsannotation:
        gerichtet = Counter()
        for row in tabelle.itertuples():
            gerichtet[row.quelle, row.ziel] += int(row.haeufigkeit)
        top3 = sorted(((paar, w) for paar, w in paare.items() if paar[0] != paar[1]),
                      key=lambda item: (-item[1], item[0]))[:3]
        paarname = 'Vokalpaare' if auswahl == 'vokale' else 'Konsonantenpaare'
        doppelname = 'Doppelvokale' if auswahl == 'vokale' else 'Doppelkonsonanten'
        fig.text(0.5, 0.180, f'Top 3 {paarname} · nach Summe beider Leserichtungen · ohne {doppelname}',
                 ha='center', fontsize=11, fontweight='bold', color=textfarbe)
        fig.text(0.5, 0.162, 'Anzahl und Anteil der jeweiligen Leserichtung innerhalb des Paares',
                 ha='center', fontsize=9, color=nebenfarbe)
        for x, ((a, b), gesamt) in zip(np.linspace(0.32, 0.68, len(top3)), top3):
            vorwaerts, rueckwaerts = sorted(((a, b), (b, a)), key=lambda p: (-gerichtet[p], p))
            for paar, y, size, color in [(vorwaerts, 0.138, 11, textfarbe), (rueckwaerts, 0.118, 10, nebenfarbe)]:
                zahl = f'{gerichtet[paar]:,}'.replace(',', '.')
                anteil = f'{100*gerichtet[paar]/gesamt:.2f}'.replace('.', ',')
                fig.text(x, y, f'{"".join(paar)}: {zahl} ({anteil} %)', ha='center', fontsize=size, color=color)
            assert gerichtet[a, b]+gerichtet[b, a] == gesamt
            top3_richtungen.append({'paar': a+b, 'gesamt': gesamt,
                                    'richtungen': {a+b: gerichtet[a, b], b+a: gerichtet[b, a]}})
    bandlegende = ('Bandfarben: beteiligte Buchstaben · Bandbreite: Häufigkeit der Nachbarschaft'
                   if modus == 'folge' else 'Bandfarben: beteiligte Buchstaben · Bandbreite: gemeinsames Auftreten im Wort') if farbverlauf else 'Bandbreite proportional zur Häufigkeit · Segment-Mindestwinkel 3,3° für lesbare Buchstaben'
    fig.text(0.5, 0.065, bandlegende,
             ha='center', fontsize=11, color=nebenfarbe)
    if aussen_schleifen:
        doppelname = 'Doppelvokale' if auswahl == 'vokale' else 'Doppelkonsonanten'
        fig.text(0.5, 0.087, f'Außenbögen: {doppelname} · Innenbänder: relative Häufigkeit innerhalb des jeweiligen Segments',
                 ha='center', fontsize=10, color=nebenfarbe)
    fig.text(0.5, 0.042, 'Segmentlängen durch Mindestwinkel angepasst · Farben nach Häufigkeitsrang innerhalb der Gruppe',
             ha='center', fontsize=11, color=nebenfarbe)
    quellenzeile = 'Thomas Mann · Buddenbrooks' if quellname.casefold() == 'buddenbrooks' else quellname
    fig.text(0.5, 0.020, f'Quelle: {quellenzeile} · Abbildung: Peter Keller', ha='center', fontsize=11, color=nebenfarbe)
    for endung in ('png', 'svg'):
        ziel = exports / f'{dateistamm}{export_suffix}.{endung}'
        fig.savefig(ziel, dpi=220, facecolor=hintergrund, bbox_inches='tight')
        print(ziel.name)
    import pandas as pd
    pd.DataFrame([{'buchstabe_a': a, 'buchstabe_b': b, 'haeufigkeit': w,
                   'darstellung': 'Außenbogen' if aussen_schleifen and a == b else 'Band'}
                  for (a, b), w in sorted(paare.items())]).to_csv(
                      exports / f'{dateistamm}{export_suffix}_baender.csv', index=False, encoding='utf-8-sig')
    meta = {'darstellung': 'Chord mit flächigen Bändern', 'alle_verbindungen': True,
            'top3_richtungen': top3_richtungen,
            'gegenrichtungen_addiert': modus == 'folge', 'selbstverbindungen_enthalten': True,
            'verbindungen_gesamt': total, 'buchstabenpaare': len(paare),
            'baender': len(paare),
            'innenbaender': sum(1 for a, b in paare if not aussen_schleifen or a != b),
            'aussenboegen': sum(1 for a, b in paare if aussen_schleifen and a == b),
            'innenanschluesse_segmentfuellend': aussen_schleifen,
            'doppelvokal_prozent': {n: 100*paare[n, n]/total for n in aktive if paare.get((n, n), 0)} if auswahl == 'vokale' else None,
            'doppelvokal_prozent_bezug': 'alle Vokal–Vokal-Verbindungen einschließlich Doppelvokalen' if auswahl == 'vokale' else None,
            'selbstverbindungen_als_band': True,
            'ringgewicht': dict(beteiligung), 'farben': farben, 'gruppen': gruppen,
            'gruppen_aggregiert': False, 'segment_minimum_grad': 3.3,
            'gruppenluecke_grad': 5, 'buchstabenluecke_grad': 0.65,
            'segmentluecken_grad': {n: float(np.rad2deg(luecken[n])) for n in aktive},
            'aeussere_gruppennamen': auswahl != 'vokale',
            'bandanschluss_e_i': 'direkt beidseits der gemeinsamen Segmentlücke' if auswahl == 'vokale' else None,
            'bandanschluss_a_i': 'am Ende des i-Segments direkt an der Lücke zu a' if auswahl == 'vokale' else None,
            'band_winkel_pro_uebergang': faktor, 'abbildung': 'Peter Keller',
            'theme': theme, 'hintergrund': hintergrund, 'band_farbverlauf': bool(farbverlauf),
            'farbabstufung': 'nach Häufigkeitsrang innerhalb der Gruppe von dunkel nach hell',
            'buchstaben_ohne_verbindungen': [n for n in namen if not beteiligung[n]],
            'auswahl': auswahl, 'verbindungen_vor_auswahl': ausgangssumme,
            'filterregel': 'Beide Enden im gewählten Buchstabensatz; keine neuen Nachbarschaften' if auswahl else None,
            'vokale': 'aeiouäöü', 'y_klassifikation': 'Konsonant (orthografische Einteilung)'}
    (exports / f'{dateistamm}{export_suffix}_metadaten.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    plt.show()
    return fig
