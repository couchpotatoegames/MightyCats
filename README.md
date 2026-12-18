# Mighty Cats

Ein kleines Browser-Spiel (Katzen-Trumpf-Stil): Name, Alter, Geschlecht und Wesen
eingeben – der Generator zeichnet daraus eine Katze als SVG. Jedes Mal mit
anderem Fell, Muster, Augenfarbe, Accessoire, Steckbrief und Spezialfähigkeit.

![Vorschau](docs/vorschau.png)

## Sofort loslegen

`index.html` im Browser öffnen – fertig. Keine Installation, keine Build-Tools,
keine externen Skripte. Die Google-Fonts-Einbindung ist optional; ohne Netz
greifen Systemschriften.

## Was passiert beim Generieren

- **Alter & Wesen** prägen Aussehen, Proportionen, Werte (Gewicht, Geschwindigkeit,
  Ausdauer, Stärke) und Verhalten: z. B. Kätzchen (großer Kopf, große Augen),
  Senioren (gemütlicher), wesenstypische Mimik und Eigenheiten.
- **Zufall & Vielfalt**: Fellfarben, Muster, Augenfarben, Accessoires, Sauberkeit
  und mehr werden variiert; Gold/Silber-Status (selten) verstärkt die Werte.
- **Spezialfähigkeiten**: Jede Katze kann jede Spezialfähigkeit bekommen (u. a.
  Ausweichen, Standhaft, Unfairer Angriff, Verfressen), mit wesenabhängigen
  Begünstigungen.
- **Spielmodus**: Oben neben dem Logo umschaltbar – zeigt Katze, Werte und
  Spezialfähigkeit als Spielkarte; neue Katzen lassen sich weiter generieren.
- **Interaktion & Sound**: Streicheln (klicken/ziehen) lässt die Katze reagieren und
  schnurren. „Miauen“ wählt je nach Alter und Gewicht aus Katzenlaut-Samples (in `sounds/`).
- **Animationen** sind reines CSS (u. a. Wippen, Blinzeln, Schwanzwedeln, Funkeln).

Die Katze ist komplett vektorbasiert und wird zur Laufzeit aus Formeln
zusammengesetzt – es gibt keine Bild-Assets. Für das Miauen werden kleine
Audio-Samples verwendet.

## Projektstruktur

```
MightyCats/
├── index.html            # das Spiel (HTML + CSS + JS in einer Datei)
├── anleitung.html        # Spielanleitung
├── app.json              # App-Manifest für CouchPotatoGameMachine
├── VERSION
├── sounds/               # Miau-Samples
├── docs/                 # Screenshots/Doku
├── tools/
│   ├── build-app.py      # baut das App-ZIP
│   ├── capture.js        # rendert Beispiel-SVGs nach out/
│   ├── svg2png.py        # rastert SVGs nach PNG
│   ├── gallery.html      # Beispiel-Galerie
│   └── check-syntax.py   # Klammer-/String-Check für Inline-JS
├── Makefile
└── out/                  # generierte SVGs/PNGs (nicht im Repo)
```

## Entwicklung

```bash
make check      # Syntax-Check des Inline-JavaScripts
make previews   # Beispielkatzen nach out/ rendern
make package    # baut dist/mightycats-app.zip
```

- `tools/capture.js` braucht **Node.js**.
- `tools/svg2png.py` braucht **Python 3** plus `librsvg-2.so.2` und `libcairo.so.2`.

## CouchPotatoGameMachine-App

Dieses Repository ist eine **Web-Static-App** für die Plattform
[`CouchPotatoGameMachine`](https://github.com/couchpotatoegames/CouchPotatoGameMachine).

```bash
make package
# erzeugt dist/mightycats-app.zip
```

Das ZIP im CouchPotato-Launcher installieren/aktualisieren. Die Spiel-Logik
(Spielmodus, Runden/Sätze/Fights) bleibt unverändert in `index.html`; es gibt
keinen App-spezifischen Server. Netzwerk/WLAN/Updates werden von der Konsole übernommen.

## Hinweise

- Alle Symbole in der Oberfläche sind Inline-SVG statt Emoji.
- HTML, CSS und JavaScript liegen größtenteils in einer Datei (`index.html`); für
  das Miauen werden zusätzlich kleine Audio-Samples aus `sounds/` geladen.
- Miau-Samples (Wikimedia Commons / Freesound, 7 Stück, im Code auf ~1,5 s begrenzt):
  - „[Meow domestic cat.ogg](https://commons.wikimedia.org/wiki/File:Meow_domestic_cat.ogg)“ von Smser, [GFDL](http://www.gnu.org/copyleft/fdl.html)
  - „[Felis silvestris catus.ogg](https://commons.wikimedia.org/wiki/File:Felis_silvestris_catus.ogg)“ von Jeanot, [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5)
  - „[Meow of a Siamese cat - freemaster2.wav](https://commons.wikimedia.org/wiki/File:Meow_of_a_Siamese_cat_-_freemaster2.wav)“ von freemaster2 (Freesound), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.en)
  - „[Meow of a pleading cat.oga](https://commons.wikimedia.org/wiki/File:Meow_of_a_pleading_cat.oga)“ von Heismark, Public Domain
  - „[Miaulementcornisg.ogg](https://commons.wikimedia.org/wiki/File:Miaulementcornisg.ogg)“ von Ilpleuttoujours, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0)
  - „[NoTrip.ogg](https://commons.wikimedia.org/wiki/File:NoTrip.ogg)“ von Heismark, Public Domain
  - „[Weibliche Britisch Kurzhaar will Futter C1277 MIAUEN.wav](https://commons.wikimedia.org/wiki/File:Weibliche_Britisch_Kurzhaar_will_Futter_C1277_MIAUEN.wav)“ von PantheraLeo1359531, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0)
