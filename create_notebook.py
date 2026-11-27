"""Erzeugt das dokumentierte Notebook; benötigt nbformat."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent
cells = []
def md(text): cells.append(nbf.v4.new_markdown_cell(text.strip()))
def code(text): cells.append(nbf.v4.new_code_cell(text.strip()))

md('''# Buchstabennetz
Wie hängen Buchstaben in einem deutschen Text zusammen? Wir zählen Verbindungen und zeichnen einen gewichteten Graphen, ohne Clusteranalyse.

**Start:** Alle Zellen von oben nach unten ausführen. Die Einstellungen in Abschnitt 1 ändern die Textquelle und Analyse. Benötigte Pakete bei Bedarf mit `%pip install -r requirements.txt` installieren und den Kernel neu starten.

- `data/`: Originaltexte und ein kurzer, selbst erstellter Demonstrationstext.
- `exports/`: PNG, SVG, vollständige Häufigkeitstabellen und Metadaten.

**Zählweisen:** `folge` zählt gerichtete, unmittelbar benachbarte Buchstaben innerhalb eines Wortes (»anna«: a→n, n→n, n→a). `wort` zählt ungerichtete Buchstabenpaare einmal pro Wortvorkommen (»anna«: a–n). Wiederholte Wörter zählen erneut. Die zweite Variante misst gemeinsames Auftreten, unabhängig von Reihenfolge und mehrfachen Buchstaben im selben Wort.''')
code('''from pathlib import Path
from collections import Counter
from itertools import combinations
from datetime import datetime, timezone
import hashlib
import json
import re
import unicodedata
import urllib.request
import urllib.error
import warnings

import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from IPython.display import display

# Notebook entweder im Projektordner oder im übergeordneten DataScience-Ordner starten.
ROOT = Path.cwd()
if not (ROOT / 'data').is_dir() and (ROOT / 'Buchstabennetz' / 'data').is_dir():
    ROOT = ROOT / 'Buchstabennetz'
DATA, EXPORTS = ROOT / 'data', ROOT / 'exports'
DATA.mkdir(exist_ok=True)
EXPORTS.mkdir(exist_ok=True)''')
md('''## 1 · Einstellungen
Standardquelle ist [Goethes *Die Leiden des jungen Werther – Band 1*](https://www.gutenberg.org/ebooks/2407), Project Gutenberg, E-Book 2407. Der UTF-8-Text wird einmal heruntergeladen und anschließend aus `data/` gelesen. Project Gutenberg (gutenberg.org) ist hier die Quelle, nicht das separate Projekt Gutenberg-DE.

Für eigene Texte: `.txt` in `data/` ablegen, `QUELLE = "datei"` und `DATEI` anpassen. Für ältere Windows-Dateien ggf. `ENCODING = "cp1252"` setzen. Bei fehlendem Internet wird ausdrücklich auf den kleinen Demotext zurückgegriffen; dessen Ergebnis ist keine belastbare Aussage über die deutsche Sprache.

`TOP_KANTEN` begrenzt nur die Zeichnung, nicht die gespeicherten Zählungen. `SELBSTKANTEN` steuert, ob Doppelbuchstaben in der Zeichnung erscheinen. Im Modus `wort` gibt es definitionsgemäß keine Selbstkanten.''')
code('''QUELLE = 'gutenberg'       # 'gutenberg' oder 'datei'
GUTENBERG_ID = 2407
DATEI = DATA / 'beispiel.txt'
ENCODING = 'utf-8-sig'
DEMO_BEI_NETZFEHLER = True

MODUS = 'folge'             # 'folge' oder 'wort'
TOP_KANTEN = 40             # None: alle Kanten
MIN_HAEUFIGKEIT = 2
SELBSTKANTEN = True
SEED = 42
assert QUELLE in {'gutenberg', 'datei'}
assert MODUS in {'folge', 'wort'}
assert TOP_KANTEN is None or (isinstance(TOP_KANTEN, int) and TOP_KANTEN > 0)
assert MIN_HAEUFIGKEIT >= 1''')
md('''## 2 · Text laden und bereinigen
Der vollständige Download bleibt unverändert erhalten. Gutenberg-Kopf und Lizenzanhang werden nur für die Analyse anhand ihrer START/END-Marker entfernt. Titel, Vorrede und editorische Zusätze innerhalb dieser Marker können weiterhin enthalten sein.

Wir vereinheitlichen Unicode und Groß-/Kleinschreibung. **ä, ö, ü und ß bleiben erhalten.** Leerzeichen, Satzzeichen, Zahlen und andere Zeichen trennen Wörter; es entstehen keine künstlichen Buchstabenfolgen über diese Grenzen. Fremdsprachige Akzentzeichen sind nicht Teil des hier gewählten Alphabets. Historische Rechtschreibung wird nicht modernisiert; Zeilenumbruch-Trennungen werden nicht automatisch repariert.''')
code('''def ohne_gutenberg_rahmen(text):
    start = re.search(r'^\\*{3}\\s*START OF (?:THE|THIS) PROJECT GUTENBERG.*?\\*{3}[^\\n]*$', text, re.M | re.I)
    ende = re.search(r'^\\*{3}\\s*END OF (?:THE|THIS) PROJECT GUTENBERG.*?\\*{3}[^\\n]*$', text, re.M | re.I)
    if start and ende and start.end() < ende.start():
        return text[start.end():ende.start()].strip(), True
    return text, False

url = None
ist_demo = False
if QUELLE == 'gutenberg':
    url = f'https://www.gutenberg.org/cache/epub/{GUTENBERG_ID}/pg{GUTENBERG_ID}.txt'
    quellpfad = DATA / f'gutenberg_{GUTENBERG_ID}.txt'
    if not quellpfad.exists():
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'Buchstabennetz/1.0'})
            with urllib.request.urlopen(request, timeout=25) as response:
                download = response.read().decode('utf-8-sig')
            if not ohne_gutenberg_rahmen(download)[1]:
                raise ValueError('Keine Gutenberg-Textmarker gefunden; Download nicht gespeichert.')
            quellpfad.write_text(download, encoding='utf-8')
        except (urllib.error.URLError, TimeoutError, UnicodeError, ValueError) as exc:
            if not DEMO_BEI_NETZFEHLER:
                raise RuntimeError('Download fehlgeschlagen. QUELLE auf datei stellen.') from exc
            warnings.warn(f'Gutenberg nicht erreichbar ({exc}). Verwende ausdrücklich DEMOTEXT.')
            quellpfad = DATA / 'beispiel.txt'
            ist_demo = True
    rohtext = quellpfad.read_text(encoding='utf-8-sig')
else:
    quellpfad = Path(DATEI)
    rohtext = quellpfad.read_text(encoding=ENCODING)
    ist_demo = quellpfad.resolve() == (DATA / 'beispiel.txt').resolve()

text, rahmen_entfernt = ohne_gutenberg_rahmen(rohtext)
if QUELLE == 'gutenberg' and not ist_demo and not rahmen_entfernt:
    raise ValueError('Gutenberg-Datei ohne gültige Marker. Cache prüfen oder als eigene Datei laden.')
normalisiert = unicodedata.normalize('NFC', text).lower()
woerter = re.findall(r'[a-zäöüß]+', normalisiert)
buchstaben = Counter(''.join(woerter))
if not buchstaben:
    raise ValueError('Keine auswertbaren Buchstaben im Text.')
quellname = 'DEMOTEXT (kurzes Beispiel)' if ist_demo else quellpfad.stem
print(f'Quelle: {quellname} | Datei: {quellpfad.name}')
print(f'Gutenberg-Rahmen entfernt: {rahmen_entfernt}')
print(f'{len(woerter):,} Wörter · {sum(buchstaben.values()):,} Buchstaben')
print(text[:500])''')
md('''## 3 · Häufigkeiten zählen
Kantengewicht = absolute Zahl der beobachteten Verbindungen. Der Anteil bezieht sich auf **alle** gezählten Verbindungen des gewählten Modus. Im Folgemodus ergänzt P(Ziel | Quelle) die Tabelle: Wie oft folgt auf den Ausgangsbuchstaben ein bestimmter Zielbuchstabe, bezogen auf dessen beobachtete Übergänge? Wortenden haben keinen Nachfolger.

Häufige Buchstaben führen häufig auch zu starken Kanten. Die Gewichte messen keine überzufällige Assoziation und sind nicht um die Einzelhäufigkeit bereinigt.''')
code('''def zaehle_verbindungen(woerter, modus):
    if modus not in {'folge', 'wort'}:
        raise ValueError('Unbekannter Modus')
    kanten = Counter()
    for wort in woerter:
        paare = zip(wort, wort[1:]) if modus == 'folge' else combinations(sorted(set(wort)), 2)
        kanten.update(paare)
    return kanten

kanten = zaehle_verbindungen(woerter, MODUS)
if not kanten:
    raise ValueError('Keine Buchstabenverbindungen. Bitte längeren Text verwenden.')
gesamt = sum(kanten.values())
ausgehend = Counter()
for (a, b), anzahl in kanten.items():
    ausgehend[a] += anzahl
tabelle = pd.DataFrame([
    {'quelle': a, 'ziel': b, 'haeufigkeit': n, 'anteil_prozent': 100*n/gesamt}
    for (a, b), n in kanten.items()
]).sort_values(['haeufigkeit', 'quelle', 'ziel'], ascending=[False, True, True]).reset_index(drop=True)
if MODUS == 'folge':
    tabelle['p_ziel_gegeben_quelle'] = [kanten[a, b] / ausgehend[a] for a, b in zip(tabelle.quelle, tabelle.ziel)]
buchstabentabelle = pd.DataFrame(buchstaben.most_common(), columns=['buchstabe', 'haeufigkeit'])
buchstabentabelle['anteil_prozent'] = 100 * buchstabentabelle.haeufigkeit / sum(buchstaben.values())
display(tabelle.head(20).round(3))''')
md('''## 4 · Gewichteter Graph
Pfeile zeigen im Folgemodus die Leserichtung; gebogene Kanten machen Gegenrichtungen unterscheidbar. Die grauen Kanten skalieren in ihrer Breite linear mit der Häufigkeit. Knotengröße skaliert mit der Buchstabenhäufigkeit. Die drei größten sichtbaren Knoten sind orange hervorgehoben (bei Gleichstand entscheidet die alphabetische Reihenfolge). Das Federlayout verwendet die Kantengewichte und einen festen Zufallsstart. Räumliche Nähe ist keine bestätigte Clusterstruktur.

Nur Buchstaben mit sichtbaren Verbindungen werden gezeichnet. Eine separate Rangliste zeigt die zehn stärksten dargestellten Verbindungen mit exakten Werten.''')
code('''sichtbar = tabelle[tabelle.haeufigkeit >= MIN_HAEUFIGKEIT].copy()
if not SELBSTKANTEN:
    sichtbar = sichtbar[sichtbar.quelle != sichtbar.ziel]
if TOP_KANTEN is not None:
    sichtbar = sichtbar.head(TOP_KANTEN)
if sichtbar.empty:
    raise ValueError('Keine sichtbaren Kanten. MIN_HAEUFIGKEIT reduzieren / Selbstkanten aktivieren.')

G = nx.DiGraph() if MODUS == 'folge' else nx.Graph()
for row in sichtbar.itertuples():
    G.add_edge(row.quelle, row.ziel, weight=int(row.haeufigkeit))
for node in G:
    G.nodes[node]['haeufigkeit'] = buchstaben[node]
# Gegenrichtungen für das Layout addieren, für die Zeichnung getrennt halten.
layout_graph = nx.Graph()
layout_graph.add_nodes_from(G)
for a, b, d in G.edges(data=True):
    vorher = layout_graph.get_edge_data(a, b, {}).get('weight', 0)
    layout_graph.add_edge(a, b, weight=vorher + d['weight'])
# Größerer bevorzugter Abstand öffnet den dichten Kern.
pos = nx.spring_layout(layout_graph, seed=SEED, weight='weight',
                       k=2.5 / np.sqrt(len(layout_graph)), iterations=400)
gewichte = np.array([d['weight'] for _, _, d in G.edges(data=True)])
groessen = [450 + 1900 * buchstaben[n] / max(buchstaben.values()) for n in G]
top_knoten = set(sorted(G, key=lambda n: (-buchstaben[n], n))[:3])
knotenfarben = ['#c45b28' if n in top_knoten else '#174552' for n in G]

fig, (ax, ax_bar) = plt.subplots(1, 2, figsize=(17, 11), gridspec_kw={'width_ratios': [2, 1]})
fig.patch.set_facecolor('#faf9f5')
ax.set_facecolor('#faf9f5')
nx.draw_networkx_edges(G, pos, ax=ax, width=0.4 + 6*gewichte/gewichte.max(),
    edge_color='#888888', alpha=0.8, arrows=True,
    arrowstyle='-|>' if MODUS == 'folge' else '-', arrowsize=16,
    connectionstyle='arc3,rad=0.16', node_size=groessen, nodelist=list(G))
nx.draw_networkx_nodes(G, pos, ax=ax, node_size=groessen, node_color=knotenfarben,
                       edgecolors='white', linewidths=1.8)
nx.draw_networkx_labels(G, pos, ax=ax, font_size=15, font_color='white', font_weight='bold')
ax.margins(0.09)
ax.set_axis_off()
top = sichtbar.head(10).iloc[::-1]
trenner = ' → ' if MODUS == 'folge' else ' – '
labels = [a + trenner + b for a, b in zip(top.quelle, top.ziel)]
bars = ax_bar.barh(labels, top.haeufigkeit, color='#91afb6')
ax_bar.bar_label(bars, padding=4, fontsize=10)
ax_bar.set_xlim(0, top.haeufigkeit.max()*1.3)
ax_bar.set_title('Stärkste Verbindungen', loc='left', fontsize=13, pad=15)
ax_bar.xaxis.set_visible(False)
ax_bar.set_facecolor('#faf9f5')
ax_bar.spines[['top', 'right', 'left', 'bottom']].set_visible(False)
ax_bar.tick_params(axis='y', length=0)
abdeckung = sichtbar.haeufigkeit.sum() / gesamt
modus_titel = 'Direkte Buchstabenfolgen' if MODUS == 'folge' else 'Gemeinsames Auftreten im Wort'
fig.suptitle(f'Buchstabennetz · {modus_titel}', fontsize=23, fontweight='bold', x=0.06, ha='left', y=0.96)
fig.text(0.06, 0.91, f'{quellname} | {sum(buchstaben.values()):,} Buchstaben | '
         f'{len(sichtbar)} Kanten sichtbar ({abdeckung:.1%} aller Verbindungen)', fontsize=12)
fig.text(0.06, 0.04, 'Knotengröße: Buchstabenhäufigkeit · Orange: drei größte Knoten · Kantenbreite: Verbindungshäufigkeit\\n'
         'Zählung innerhalb von Wörtern · ä, ö, ü, ß separat · keine Clusteranalyse', fontsize=11, color='#555555')
fig.subplots_adjust(top=0.85, bottom=0.13, left=0.03, right=0.96, wspace=0.25)
dateistamm = f'buchstabennetz_{quellpfad.stem}_{MODUS}'
for endung in ('png', 'svg'):
    fig.savefig(EXPORTS / f'{dateistamm}.{endung}', dpi=220, facecolor=fig.get_facecolor(), bbox_inches='tight')
plt.show()''')
md('''## 5 · Tabellen und Metadaten exportieren
Die CSV-Dateien enthalten alle beobachteten Verbindungen bzw. Buchstaben; die zusätzliche sichtbare Kantentabelle dokumentiert den Filter. GraphML enthält den gezeichneten Graphen mit Gewichten. Metadaten halten Quelle, Analyseparameter, Softwareversionen und einen SHA-256-Fingerabdruck des eingelesenen Textes fest. Erneutes Ausführen überschreibt die Exporte für dieselbe Quelle und denselben Modus.

**Nächste Experimente:** `MODUS = "wort"`, verschiedene Texte vergleichen oder die Zahl sichtbarer Kanten verändern. Für Textvergleiche Anteile statt absoluter Häufigkeiten verwenden und Unterschiede in Textlänge, Genre und historischer Orthografie berücksichtigen.''')
code('''tabelle.to_csv(EXPORTS / f'{dateistamm}_kanten.csv', index=False, encoding='utf-8-sig')
sichtbar.to_csv(EXPORTS / f'{dateistamm}_sichtbare_kanten.csv', index=False, encoding='utf-8-sig')
buchstabentabelle.to_csv(EXPORTS / f'{dateistamm}_buchstaben.csv', index=False, encoding='utf-8-sig')
nx.write_graphml(G, EXPORTS / f'{dateistamm}.graphml')
metadaten = {
    'erstellt_utc': datetime.now(timezone.utc).isoformat(),
    'datei': str(quellpfad), 'angeforderte_quelle': QUELLE,
    'angeforderte_url': url, 'demotext': ist_demo,
    'sha256_eingelesener_text': hashlib.sha256(rohtext.encode('utf-8')).hexdigest(),
    'gutenberg_rahmen_entfernt': rahmen_entfernt,
    'modus': MODUS, 'wortgrenzen': True, 'alphabet': 'abcdefghijklmnopqrstuvwxyzäöüß',
    'top_kanten': TOP_KANTEN, 'min_haeufigkeit': MIN_HAEUFIGKEIT,
    'selbstkanten_sichtbar': SELBSTKANTEN, 'layout_seed': SEED,
    'woerter': len(woerter), 'buchstaben': sum(buchstaben.values()),
    'verbindungen': gesamt, 'sichtbare_verbindungen_anteil': float(abdeckung),
    'versionen': {name: __import__(name).__version__ for name in ['numpy', 'pandas', 'networkx', 'matplotlib']},
}
(EXPORTS / f'{dateistamm}_metadaten.json').write_text(json.dumps(metadaten, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Abbildung und Analysedaten gespeichert in: {EXPORTS.resolve()}')''')

md('''## 6 · Alternative Ansichten: Linie und Kreis
Beide Ansichten erscheinen ohne Balkendiagramm. Die Linie verwendet die gefilterten Verbindungen des Netzwerkgraphs. Das echte Chord-Diagramm verwendet dagegen **alle beobachteten Verbindungen aus `tabelle`**, unabhängig von `TOP_KANTEN`, `MIN_HAEUFIGKEIT` und `SELBSTKANTEN`. Buchstaben sind nach absteigender Häufigkeit angeordnet; Gleichstände werden alphabetisch sortiert.

- **Linie (Bogendiagramm):** Häufigkeit nimmt von links nach rechts ab. Im Folgemodus verlaufen Übergänge nach rechts oberhalb und Übergänge nach links unterhalb der Linie.
- **Kreis (Chord-Diagramm):** Ringsegmente und flächige Bänder statt Knoten und Linien. Gegenrichtungen werden addiert: e→n und n→e bilden ein gemeinsames Band. Die Bandbreite entspricht der absoluten Häufigkeit, die Segmentlänge der Summe aller beteiligten Bandenden. Selbstverbindungen belegen zwei Enden im selben Segment. Die Reihenfolge beginnt ab 12 Uhr im Uhrzeigersinn. Buchstaben ohne jede Verbindung haben kein Ringsegment. Die Richtung wird hier nicht dargestellt; sie bleibt in der ursprünglichen Tabelle erhalten.

In der Linie zeigt die Knotengröße die Buchstabenhäufigkeit; Pfeilspitzen zeigen im Folgemodus die Richtung. Orange markiert die drei häufigsten Buchstaben. Im Kreis erhalten Bänder die Farbe des häufigeren beteiligten Buchstabens. Die drei häufigsten Buchstaben haben abgestufte Orangetöne; die übrigen einen Blau-Petrol-Verlauf, jeweils nach Häufigkeitsrang von dunkel nach hell. Separate Exporte erhalten die Zusätze `_linie` und `_kreis`. Die Kreisansicht speichert zusätzlich die vollständige Bandtabelle und eigene Metadaten. Ihre Zeichenfunktion liegt in `chord_diagramm.py`.''')
code('''from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path as PlotPath

reihenfolge = sorted(buchstaben, key=lambda n: (-buchstaben[n], n))
rang = {n: i for i, n in enumerate(reihenfolge)}
alternative_groessen = [450 + 1900 * buchstaben[n] / max(buchstaben.values()) for n in reihenfolge]
alternative_farben = ['#c45b28' if i < 3 else '#174552' for i in range(len(reihenfolge))]
gerichtet = MODUS == 'folge'

def alternative_zeichnen(variante):
    kreis = variante == 'kreis'
    anzahl = len(reihenfolge)
    fig_alt, ax_alt = plt.subplots(figsize=(13, 13) if kreis else (max(19, anzahl * 0.85), 10))
    fig_alt.patch.set_facecolor('#faf9f5')
    ax_alt.set_facecolor('#faf9f5')
    if kreis:
        winkel = np.pi / 2 - np.arange(anzahl) * 2 * np.pi / anzahl
        positionen = {n: np.array([np.cos(w), np.sin(w)]) for n, w in zip(reihenfolge, winkel)}
        ax_alt.set_aspect('equal')
        ax_alt.set_xlim(-1.25, 1.25)
        ax_alt.set_ylim(-1.25, 1.25)
    else:
        positionen = {n: np.array([float(i), 0.0]) for i, n in enumerate(reihenfolge)}
        ax_alt.set_xlim(-0.8, max(anzahl - 1, 1) + 0.8)
        ax_alt.set_ylim(-1, 1)
    # Erst die schwachen Kanten, damit starke Verbindungen sichtbar darüber liegen.
    for row in sichtbar.sort_values('haeufigkeit').itertuples():
        a, b = row.quelle, row.ziel
        p, q = positionen[a], positionen[b]
        breite = 0.4 + 6 * row.haeufigkeit / sichtbar.haeufigkeit.max()
        stil = '-|>' if gerichtet else '-'
        if a == b:
            # Schleife außerhalb des Kreises bzw. unterhalb der Grundlinie.
            radial = p if kreis else np.array([0.0, -1.0])
            tangent = np.array([-radial[1], radial[0]])
            radius = 0.05 if kreis else 0.12
            start = p + radius * radial - radius * tangent
            ende = p + radius * radial + radius * tangent
            hoehe = 0.32 if kreis else 0.42
            pfad = PlotPath([start, p + hoehe*radial - 2*radius*tangent,
                             p + hoehe*radial + 2*radius*tangent, ende],
                            [PlotPath.MOVETO, PlotPath.CURVE4, PlotPath.CURVE4, PlotPath.CURVE4])
            patch = FancyArrowPatch(path=pfad, arrowstyle=stil, mutation_scale=15,
                                    linewidth=breite, color='#888888', alpha=0.7)
        elif kreis:
            # Nach innen gerichtete Bézierkurven; Gegenrichtungen werden versetzt.
            differenz = q - p
            normal = np.array([-differenz[1], differenz[0]]) / np.linalg.norm(differenz)
            c1, c2 = 0.30*p + 0.09*normal, 0.30*q + 0.09*normal
            # Endpunkte vom Knotenzentrum absetzen, damit Pfeilspitzen sichtbar bleiben.
            rp = 0.035 + 0.038*np.sqrt(buchstaben[a]/max(buchstaben.values()))
            rq = 0.035 + 0.038*np.sqrt(buchstaben[b]/max(buchstaben.values()))
            start = p + rp*(c1-p)/np.linalg.norm(c1-p)
            ende = q + rq*(c2-q)/np.linalg.norm(c2-q)
            pfad = PlotPath([start, c1, c2, ende],
                            [PlotPath.MOVETO, PlotPath.CURVE4, PlotPath.CURVE4, PlotPath.CURVE4])
            patch = FancyArrowPatch(path=pfad, arrowstyle=stil, mutation_scale=15,
                                    linewidth=breite, color='#888888', alpha=0.65)
        else:
            # Höhe nach Rangabstand, Richtung nach Leserichtung.
            hoehe = 0.18 + 0.70*abs(rang[b]-rang[a])/max(anzahl-1, 1)
            if gerichtet and rang[b] < rang[a]:
                hoehe = -hoehe
            pfad = PlotPath([p, p + [0, hoehe], q + [0, hoehe], q],
                            [PlotPath.MOVETO, PlotPath.CURVE4, PlotPath.CURVE4, PlotPath.CURVE4])
            # Pfeile enden oberhalb/unterhalb der Knoten, passend zur Knotengröße.
            radius_a = 0.035 + 0.035*np.sqrt(buchstaben[a]/max(buchstaben.values()))
            radius_b = 0.035 + 0.035*np.sqrt(buchstaben[b]/max(buchstaben.values()))
            pfad.vertices[0, 1] = np.sign(hoehe)*radius_a
            pfad.vertices[-1, 1] = np.sign(hoehe)*radius_b
            patch = FancyArrowPatch(path=pfad, arrowstyle=stil, mutation_scale=15,
                                    linewidth=breite, color='#888888', alpha=0.65)
        ax_alt.add_patch(patch)
    punkte = np.array([positionen[n] for n in reihenfolge])
    ax_alt.scatter(punkte[:, 0], punkte[:, 1], s=alternative_groessen,
                   c=alternative_farben, edgecolors='white', linewidths=1.8, zorder=3)
    for n in reihenfolge:
        ax_alt.text(*positionen[n], n, ha='center', va='center', fontsize=15,
                    color='white', fontweight='bold', zorder=4)
    ax_alt.set_axis_off()
    titel = 'Chord-Diagramm im Kreis' if kreis else 'Bogendiagramm auf einer Linie'
    fig_alt.suptitle(f'Buchstabennetz · {titel}', fontsize=23, fontweight='bold', y=0.96)
    richtung = 'ab 12 Uhr im Uhrzeigersinn' if kreis else 'von links nach rechts'
    fig_alt.text(0.5, 0.915, f'{quellname} | {modus_titel} | {len(sichtbar)} Verbindungen',
                 ha='center', fontsize=11)
    fig_alt.text(0.5, 0.055, f'Buchstaben nach Häufigkeit: {richtung} · Orange: Top 3',
                 ha='center', fontsize=11, color='#555555')
    fig_alt.text(0.5, 0.03, 'Knotengröße: Buchstabenhäufigkeit · Kantenbreite: Verbindungshäufigkeit',
                 ha='center', fontsize=11, color='#555555')
    fig_alt.subplots_adjust(top=0.88, bottom=0.10, left=0.03, right=0.97)
    for endung in ('png', 'svg'):
        ziel = EXPORTS / f'{dateistamm}_{variante}.{endung}'
        fig_alt.savefig(ziel, dpi=220, facecolor=fig_alt.get_facecolor(), bbox_inches='tight')
        print(ziel.name)
    plt.show()
    return fig_alt

fig_linie = alternative_zeichnen('linie')
import sys
import importlib
if str(ROOT.resolve()) not in sys.path:
    sys.path.insert(0, str(ROOT.resolve()))
import chord_diagramm
importlib.reload(chord_diagramm)
fig_kreis = chord_diagramm.zeichne_chord(
    tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS)''')

md('''## 7 · Ergänzung: Chord-Diagramm mit acht Gruppen
Diese zusätzliche Ansicht erhält die bisherige Detailansicht. **e, n und i** bleiben als einzelne Segmente erhalten und haben eigene Farben (Orange, Petrolblau, Violett). Für vergleichbare Darstellungen bleibt diese Zuordnung auch bei anderen Texten fest.

| Gruppe | Buchstaben |
|---|---|
| Übrige Vokale | a, o, u, ä, ö, ü |
| Verschlusslaute | b, d, g, k, p, t |
| Reibelaute | f, s, v, w, z, ß |
| Weitere Konsonanten | h, l, m, r |
| Selten / mehrdeutig | c, j, q, x, y |

Die Einteilung ist eine pragmatische Gruppierung von Schriftzeichen, keine exakte Lautklassifikation. Alle Verbindungen werden anhand dieser Zuordnung aufsummiert; Gegenrichtungen bilden ein Band. Auch Verbindungen innerhalb derselben Gruppe bleiben erhalten. Es entstehen höchstens **36 Bänder** statt hunderter Einzelverbindungen. Im Modus `wort` bleiben die gezählten Buchstabenpaare die Zähleinheit: Ein Wort mit mehreren Paaren derselben Gruppen trägt entsprechend mehrfach zum aggregierten Band bei.

Ringlänge und Bandbreite zeigen Verbindungsgewichte; die Reihenfolge richtet sich nach der summierten Buchstabenhäufigkeit. Die Bandfarbe stammt vom häufigeren beteiligten Segment. Die übrigen Gruppen erhalten gedeckte Farben. Exporte: `_kreis_gruppiert.png`, `.svg`, Bandtabelle, Buchstabenzuordnung und Metadaten. Kein Kantenfilter; Summenprüfungen sichern die vollständige Aggregation.''')
code('''import sys
import importlib
if str(ROOT.resolve()) not in sys.path:
    sys.path.insert(0, str(ROOT.resolve()))
import chord_gruppiert
importlib.reload(chord_gruppiert)
fig_chord_gruppiert = chord_gruppiert.zeichne_gruppiertes_chord(
    tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS)''')

md('''## Ergänzung · Einzelbuchstaben in Segmentgruppen
Die zusätzliche Ansicht ordnet einzelne Buchstabensegmente in den vereinbarten Gruppen an, ohne Gruppenaggregation. Gegenrichtungen bleiben wie im bisherigen Chord zusammengefasst. Innerhalb jeder Gruppe werden die Buchstaben nach Häufigkeit sortiert und erhalten eine abgestufte Farbfamilie. e/n/i bleiben ein fester orangefarbener Block. Gruppenabstand: 5°, Buchstabenabstand: 0,65°.

Alle Bänder bleiben proportional zu ihren Häufigkeiten. Mindestsegmentwinkel von 3,3° ermöglichen Beschriftungen im Ring; freie Ränder kompensieren die breiteren Segmente, deren Längen dadurch nicht mehr exakt proportional sind. Die Gruppennamen folgen außen dem Kreis. Die Einteilung ist eine pragmatische Schriftzeichen-Gruppierung, keine exakte Lautklassifikation. Alle bisherigen Ansichten bleiben erhalten. Separate Exporte: `_kreis_segmentgruppen`.''')
code('''import sys
import importlib
if str(ROOT.resolve()) not in sys.path:
    sys.path.insert(0, str(ROOT.resolve()))
import chord_segmentgruppen
importlib.reload(chord_segmentgruppen)
fig_segmentgruppen = chord_segmentgruppen.zeichne_segmentgruppen(
    tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS)''')

md('## Ergänzung · Dark Theme\nSeparate Nachtversion der Einzelbuchstaben-Ansicht mit Segmentgruppen. Tiefes Nachtblau, leuchtendes Orange, Türkis, Blau, Gold, Rosa und Violett orientieren sich farblich an kosmischen Wissenschaftsgrafiken von Kurzgesagt ([Farbreferenz](https://shop-us.kurzgesagt.org/collections/space-astronomy-posters)). Die Grafik verwendet eigene Gestaltung und dieselben Analysedaten.\n\nAnordnung, Gruppierung, Segmentgrößen und Bandbreiten sind identisch zur hellen Variante. Alle Einzelverbindungen bleiben enthalten, die Bänder sind für den dunklen Hintergrund etwas deckender. Innerhalb jeder Farbfamilie sind häufigere Buchstaben dunkler und seltener vorkommende heller. Titel, Ringbeschriftung und Urheberzeile bleiben erhalten.\n\nExport unter `_kreis_segmentgruppen_dark` als PNG/SVG sowie Bandtabelle und Metadaten. Die bisherigen Exportdateien werden nicht überschrieben.\n')
code("import sys\nimport importlib\nif str(ROOT.resolve()) not in sys.path:\n    sys.path.insert(0, str(ROOT.resolve()))\nimport chord_segmentgruppen\nimportlib.reload(chord_segmentgruppen)\nfig_chord_dark = chord_segmentgruppen.zeichne_segmentgruppen(\n    tabelle, buchstaben, EXPORTS, dateistamm, quellname, MODUS, theme='dark')\n")

nb = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python', 'version': '3'}})
nbf.validate(nb)
nbf.write(nb, ROOT / 'Buchstabennetz.ipynb')
print(ROOT / 'Buchstabennetz.ipynb')
