# Katzen-Generator

Ein kleines Browser-Spiel: Name, Alter und Geschlecht eingeben – der Generator
zeichnet daraus eine Katze als SVG. Jedes Mal mit anderem Fell, Muster,
Augenfarbe und Accessoire.

![Vorschau](docs/vorschau.png)

## Sofort loslegen

`index.html` im Browser öffnen – fertig. Keine Installation, keine Build-Tools,
keine externen Skripte. Die Google-Fonts-Einbindung ist optional; ohne Netz
greifen Systemschriften.

Lokal per Server (z. B. für WSL nach Windows):

```bash
cd katzen-generator
python3 -m http.server 8000 --bind 0.0.0.0
# dann: http://localhost:8000/
```

## Was passiert beim Generieren

- **Alter** steuert die Proportionen: `0` = Kätzchen (großer Kopf, kleiner
  Körper, größere Augen), `1–7` = erwachsen, ab `8` = Senior mit halb
  geschlossenen Lidern.
- **Zufall**: 8 Fellfarben, 5 Muster (getigert, gefleckt, Smoking, einfarbig,
  Söckchen), 6 Augenfarben, 7 Accessoires (Schleife, Blume, Schal, Brille, keins).
  Die Halsbandfarbe wird so gewählt, dass sie sich vom Fell abhebt.
- **Name/Alter/Geschlecht** landen in der Beschriftung, inklusive umgerechneter
  Katzenjahre nach der üblichen Formel (1. Jahr ≈ 15, 2. Jahr ≈ +9, danach +4).
- **Animationen** sind reines CSS: sanftes Wippen, Blinzeln, Schwanzwedeln,
  funkelnde Sterne.
- **Bild speichern** serialisiert das SVG, rastert es über ein `<canvas>` und
  lädt es als PNG herunter.
- **Schnurren** erzeugt einen kurzen Purr-Sound per Web Audio (gefiltertes
  Rauschen, mit 24 Hz amplitudenmoduliert).

Die Katze ist komplett vektorbasiert und wird zur Laufzeit aus Formeln
zusammengesetzt – es gibt keine Bild-Assets.

## Projektstruktur

```
katzen-generator/
├── index.html            # das Spiel (HTML + CSS + JS in einer Datei)
├── docs/                 # Screenshots für die Doku
├── tools/
│   ├── capture.js        # führt den Spiel-Code in Node aus, schreibt SVGs nach out/
│   ├── svg2png.py        # rastert SVGs per librsvg/cairo (ohne Zusatzpakete)
│   ├── gallery.html      # Beispiel-Galerie, nutzt die PNGs aus out/
│   └── check-syntax.py   # Klammer-/String-Check für den Inline-JS-Teil
├── Makefile
└── out/                  # generierte SVGs/PNGs (nicht im Repo)
```

## Entwicklung

```bash
make check      # Syntax-Check des Inline-JavaScripts
make previews   # 7 Beispielkatzen nach out/ rendern
make serve      # lokaler Server auf Port 8000
```

- `tools/capture.js` braucht **Node.js**. Es stubbt `document`, feuert das
  Formular-Submit-Event und liest das erzeugte SVG aus dem DOM – so wird
  wirklich der ausgelieferte Code getestet, nicht eine Kopie.
- `tools/svg2png.py` braucht **Python 3** plus `librsvg-2.so.2` und
  `libcairo.so.2`. Die Anbindung läuft über `ctypes`, weil auf manchen Systemen
  die PyGObject-Typelibs für Rsvg/GdkPixbuf fehlen.
- Screenshots der Seite selbst wurden mit Chrome headless erzeugt:
  `chrome --headless=new --screenshot=... --window-size=1280,1010 index.html?demo=1`
  (`?demo=1` erzeugt beim Laden sofort eine Zufallskatze).

## Hinweise

- Alle Symbole in der Oberfläche sind Inline-SVG statt Emoji – auf Systemen
  ohne Emoji-Font (z. B. schlanke Linux-Installationen) würden Emojis sonst als
  leere Kästchen erscheinen.
- `prefers-reduced-motion` ist nicht gesondert behandelt; die Animationen sind
  aber rein dekorativ und blockieren keine Bedienung.
- Die Datei ist bewusst ein Single-File-Projekt: einfach weitergeben oder
  irgendwo statisch hosten.
