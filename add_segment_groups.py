"""Einmalige Erstellung der ergänzenden Detailansicht mit Segmentgruppen."""
from pathlib import Path

root = Path(__file__).resolve().parent
target = root / 'chord_segmentgruppen.py'
if target.exists():
    raise SystemExit('Renderer existiert bereits; direkt bearbeiten.')
source = (root / 'chord_diagramm.py').read_text(encoding='utf-8')
source = source.replace('def zeichne_chord(', 'def zeichne_segmentgruppen(')
start = source.index('    namen = sorted(')
end = source.index('    beteiligung = Counter()', start)
source = source[:start] + '''    gruppen = {
        'Häufigste Buchstaben': 'eni',
        'Übrige Vokale': 'aouäöü',
        'Verschlusslaute': 'bdgkpt',
        'Reibelaute': 'fsvwzß',
        'Weitere Konsonanten': 'hlmr',
        'Selten / mehrdeutig': 'cjqxy',
    }
    zuordnung = {b: g for g, letters in gruppen.items() for b in letters}
    assert len(zuordnung) == 30
    if set(buchstaben) - set(zuordnung):
        raise ValueError('Buchstaben ohne Gruppenzuordnung.')
    namen = [n for letters in gruppen.values()
             for n in sorted(letters, key=lambda n: (-buchstaben.get(n, 0), n))
             if buchstaben.get(n, 0) > 0]
''' + source[end:]
start = source.index('    rang = ')
end = source.index('    # Jedes Band', start)
source = source[:start] + '''    haeufigkeitsrang = {n: i for i, n in enumerate(sorted(buchstaben, key=lambda n: (-buchstaben[n], n)))}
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

''' + source[end:]
source = source.replace('np.isclose(cursor[n], segmente[n][1])', 'np.isclose(cursor[n], segmente[n][1]+polster[n])')
source = source.replace('key=lambda n: rang[n])]', 'key=lambda n: haeufigkeitsrang[n])]')
source = source.replace("edgecolor='none', alpha=0.55, zorder=1)",
                        "edgecolor='none', alpha=0.18 + 0.48*np.sqrt(gewicht/max(paare.values())), zorder=1)")
start = source.index('    for n, (start, ende) in segmente.items():')
end = source.index('    ax.set_axis_off()', start)
source = source[:start] + '''    for n, (start, ende) in segmente.items():
        ax.add_patch(Wedge((0, 0), 1.075, np.rad2deg(ende), np.rad2deg(start),
                           width=0.085, facecolor=farben[n], edgecolor='none', zorder=3))
        theta = (start+ende)/2
        rotation = np.rad2deg(theta) % 180 - 90
        rgb = to_rgb(farben[n])
        helligkeit = sum(c*w for c, w in zip(rgb, (0.2126, 0.7152, 0.0722)))
        ax.text(*punkt(theta, 1.032), n, ha='center', va='center', fontsize=13,
                rotation=rotation, rotation_mode='anchor', fontweight='bold',
                color='#17252b' if helligkeit > 0.57 else 'white', zorder=4)

    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fig.subplots_adjust(top=0.84, bottom=0.14, left=0.04, right=0.96)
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
                        color='#37474f', rotation=np.rad2deg(w)+(90 if richtung==1 else -90),
                        rotation_mode='anchor', zorder=5)
            lauf += breite

    for gruppe in gruppen:
        members = [n for n in aktive if zuordnung[n] == gruppe]
        if not members:
            continue
        start, ende = segmente[members[0]][0], segmente[members[-1]][1]
        theta = (start+ende)/2
        if gruppe == 'Selten / mehrdeutig':
            bogen_text('Selten /', theta, 1.12, start-ende)
            bogen_text('mehrdeutig', theta, 1.17, start-ende)
        else:
            bogen_text(gruppe, theta, 1.12, start-ende+grosse_luecke*0.5)
''' + source[end:]
source = source.replace("'Buchstabennetz · Chord-Diagramm'", "'Buchstabennetz'")
source = source.replace("f'{text} · alle beobachteten Verbindungen, einschließlich Doppelbuchstaben'",
                        "f'{text} · Einzelbuchstaben nach Gruppen angeordnet · keine Gruppenaggregation'")
source = source.replace("'Bandbreite: gemeinsame Häufigkeit · Ringsegment: Summe der Bandenden'",
    "'Bandbreite proportional zur Häufigkeit · Segment-Mindestwinkel 3,3° für lesbare Buchstaben'")
source = source.replace("'Orange: Top 3 · Blau–Petrol: übrige Buchstaben · Je häufiger, desto dunkler (innerhalb der Palette)'",
    "'Segmentlängen durch Mindestwinkel angepasst · Farben nach Häufigkeitsrang innerhalb der Gruppe'")
source = source.replace('fig.subplots_adjust(top=0.85, bottom=0.10, left=0.03, right=0.97)',
    "fig.text(0.5, 0.020, 'Abbildung: Peter Keller', ha='center', fontsize=11, color='#555555')")
source = source.replace('_kreis', '_kreis_segmentgruppen')
source = source.replace("'ringgewicht': dict(beteiligung), 'farben': farben,",
    "'ringgewicht': dict(beteiligung), 'farben': farben, 'gruppen': gruppen,\n            'gruppen_aggregiert': False, 'segment_minimum_grad': 3.3,\n            'gruppenluecke_grad': 5, 'buchstabenluecke_grad': 0.65,\n            'band_winkel_pro_uebergang': faktor, 'abbildung': 'Peter Keller',")
source = source.replace("'nach Häufigkeitsrang, innerhalb jeder Palette von dunkel nach hell'",
    "'nach Häufigkeitsrang innerhalb der Gruppe von dunkel nach hell'")
target.write_text(source, encoding='utf-8')
