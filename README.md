# Mighty Cats

Ein kleines Browser-Spiel (Katzen-Trumpf-Stil): Name, Alter, Geschlecht und Wesen
eingeben – der Generator zeichnet daraus eine Katze als SVG. Jedes Mal mit
anderem Fell, Muster, Augenfarbe, Accessoire, Steckbrief und Spezialfähigkeit.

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

Den QR-Code gibt es unter `qr.html` (bzw. `http://localhost:8000/katzen-generator/qr.html`),
die Bilddateien liegen als `qr-code.svg` und `qr-code.png` daneben.

## Was passiert beim Generieren

- **Alter & Wesen** prägen Aussehen, Proportionen, Werte (Gewicht, Geschwindigkeit,
  Ausdauer, Stärke) und Verhalten: z. B. Kätzchen (großer Kopf, große Augen),
  Senioren (gemütlicher), wesenstypische Mimik und Eigenheiten.
- **Zufall & Vielfalt**: Fellfarben, Muster, Augenfarben, Accessoires, Sauberkeit
  und mehr werden variiert; Gold-Katzen (super) erhalten verstärkte Werte.
- **Spezialfähigkeiten**: Jede Katze kann jede Spezialfähigkeit bekommen (u. a.
  Ausweichen, Standhaft, Unfairer Angriff, Verfressen), mit wesenabhängigen
  Begünstigungen.
- **Spielmodus**: Oben neben dem Logo umschaltbar – zeigt Katze, Werte und
  Spezialfähigkeit als Spielkarte (oberer Teil Katze, unterer Teil Werte/Fähigkeit);
  neue Katzen lassen sich weiter generieren. Grauer Rahmen = normal, goldener Rahmen
  = super (immer sichtbar).
- **Interaktion & Sound**: Streicheln (klicken/ziehen) lässt die Katze reagieren und
  schnurren (Augen schließen, Köpfchen neigen, Web-Audio-Schnurren). „Miauen“
  wählt je nach Alter und Gewicht aus 7 Katzenlaut-Samples (ca. 1,5 s, in `sounds/`).
- **Animationen** sind reines CSS (u. a. Wippen, Blinzeln, Schwanzwedeln, Funkeln).
  Der Tipp im Formular ist einblendbar. Die Katzenweisheit erscheint unten.

Die Katze ist komplett vektorbasiert und wird zur Laufzeit aus Formeln
zusammengesetzt – es gibt keine Bild-Assets. Für das Miauen wird ein kleines
Audio-Sample verwendet.

## Projektstruktur

```
katzen-generator/
├── index.html            # das Spiel (HTML + CSS + JS in einer Datei)
├── qr.html               # Seite, die den QR-Code groß anzeigt
├── qr-code.svg/.png      # QR-Code auf die Spiel-URL
├── sounds/
│   ├── meow-domestic.ogg         # Miau (ca. 1,15 s)
│   ├── meow-felis.ogg            # Miau (ca. 1,67 s)
│   ├── meow-siamese.wav          # Miau (ca. 1,52 s)
│   ├── meow-pleading.ogg         # Miau (~11,8 s, auf ~1,5 s begrenzt)
│   ├── meow-miaulement.ogg       # Miau (~8,8 s, auf ~1,5 s begrenzt)
│   ├── meow-notrip.ogg           # Miau (~11,1 s, auf ~1,5 s begrenzt)
│   └── meow-britisch.wav         # Miau (~17 s, auf ~1,5 s begrenzt)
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

## QR-Code

`qr-code.svg` wird aus `http://localhost:8000/katzen-generator/` erzeugt
(Fehlerkorrektur M, Version 3, 29 × 29 Module, 4 Module Ruhezone). Neu erzeugen:

```bash
pip install qrcode            # reine Python-Bibliothek, kein Pillow nötig
python3 - <<'PY'
import qrcode, qrcode.image.svg
url = "http://localhost:8000/katzen-generator/"
qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=4)
qr.add_data(url); qr.make(fit=True)
qr.make_image(image_factory=qrcode.image.svg.SvgPathImage).save("qr-code.svg")
PY
```

Für ein anderes Ziel (z. B. die LAN-IP) einfach `url` austauschen und
`qr-code.png` neu rastern (`python3 tools/svg2png.py` arbeitet allerdings auf
`out/`; für den QR genügt ein beliebiger SVG-zu-PNG-Konverter).

## Hinweise

- Alle Symbole in der Oberfläche sind Inline-SVG statt Emoji – auf Systemen
  ohne Emoji-Font (z. B. schlanke Linux-Installationen) würden Emojis sonst als
  leere Kästchen erscheinen.
- `prefers-reduced-motion` ist nicht gesondert behandelt; die Animationen sind
  aber rein dekorativ und blockieren keine Bedienung.
- HTML, CSS und JavaScript liegen größtenteils in einer Datei (`index.html`); für
  das Miauen wird zusätzlich ein kleines Audio-Sample aus `sounds/` geladen.
- Miau-Samples (Wikimedia Commons / Freesound, 7 Stück, Auswahl nach Alter/Gewicht, im Code auf ~1,5 s begrenzt):
  - „[Meow domestic cat.ogg](https://commons.wikimedia.org/wiki/File:Meow_domestic_cat.ogg)“ von Smser, [GFDL](http://www.gnu.org/copyleft/fdl.html)
  - „[Felis silvestris catus.ogg](https://commons.wikimedia.org/wiki/File:Felis_silvestris_catus.ogg)“ von Jeanot, [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5)
  - „[Meow of a Siamese cat - freemaster2.wav](https://commons.wikimedia.org/wiki/File:Meow_of_a_Siamese_cat_-_freemaster2.wav)“ von freemaster2 (Freesound), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.en)
  - „[Meow of a pleading cat.oga](https://commons.wikimedia.org/wiki/File:Meow_of_a_pleading_cat.oga)“ von Heismark, Public Domain
  - „[Miaulementcornisg.ogg](https://commons.wikimedia.org/wiki/File:Miaulementcornisg.ogg)“ von Ilpleuttoujours, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0)
  - „[NoTrip.ogg](https://commons.wikimedia.org/wiki/File:NoTrip.ogg)“ von Heismark, Public Domain
  - „[Weibliche Britisch Kurzhaar will Futter C1277 MIAUEN.wav](https://commons.wikimedia.org/wiki/File:Weibliche_Britisch_Kurzhaar_will_Futter_C1277_MIAUEN.wav)“ von PantheraLeo1359531, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0)

## CouchPotatoGameMachine-App

Dieses Repository ist jetzt **nur noch die App**. Gerät, WLAN, Installer und Updates
liefert die Plattform [`CouchPotatoGameMachine`](https://github.com/couchpotatoegames/CouchPotatoGameMachine).

```bash
make package
# erzeugt dist/mightycats-app.zip
```

Installiere das ZIP im CouchPotato-Launcher (`http://couchpotato.local/`) unter
„App installieren (ZIP)“ oder per URL. Danach startet die App unter
`http://couchpotato.local/apps/mightycats/`.

Die Spiel-Logik – insbesondere Spielmodus und Runden/Sätze/Fights – bleibt
unverändert in `index.html`; es gibt keinen App-spezifischen Server und keinen
eigenen Port. Alte Geräteinstallationen (`serve_dual.py`, `deploy/`, `wifi.html`)
gehören zur alten MightyCats-Plattform und werden durch ein sauberes
CouchPotato-Image ersetzt.
