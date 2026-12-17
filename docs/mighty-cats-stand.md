# Mighty Cats – Stand (Agent-Notiz)

## Projekt
- Repo: `/home/carsten/katzen-generator`
- App: `index.html` (Single-File HTML/CSS/JS)
- Start lokal: `python3 -m http.server 8000 --bind 0.0.0.0` aus `/home/carsten` oder Repo; im LAN-Setup über `http://192.168.178.31:8000/katzen-generator/`
- Syntaxcheck: `python3 tools/check-syntax.py`

## Aktueller Stand (dieser Session)

### Spielmodus/UI
- Spielmodus kompakt/bildschirmfüllend: Karte nutzt Viewport-Höhe, Wertebereich kompakt, Katzenbild groß.
- Beim Aktivieren des Spielmodus wird zur Karte gescrollt; nach oben scrollen zeigt Header/Spielmodus-Button zum Beenden.
- Header-Beschreibung im Spielmodus ausgeblendet.
- Game-Button in Karte: „nächste Katze“ (`#surpriseGame`).
- Bei fehlender Spezialfähigkeit bleibt im Spielmodus ein leerer reservierter Bereich (`.ability-empty`).

### Interaktion/Audio
- Streicheln/Schnurren: durch Streichen über die Katze (mittlere Zone 20%–80% der Szene). Seitenzonen erlauben Scrollen.
- Kurzer Tap/Stupser auf Katze: Miauen.
- `touchmove` wird beim Petting verhindert; außerhalb der Katzenzone normales Scrollen.
- Schnurren wird mit Dauer/Intensität des Streichelns lauter (`purrIntensity`).
- Schnurren stärker ans Alter/Stage angepasst (Kitten heller/schneller, Senior tiefer/langsamer etc.).
- Beim Miauen öffnet die Katze den Mund (`.meowing`, `mouth-open`/`mouth-closed`).

### Werte/Steckbrief
- „/17 gesamt“ nicht mehr angezeigt. 17 bleibt interne Basis.
- Endwert fett, Klammern: `(Basis X, Silber/Gold ×..., SF=+Y)`.

### Namen
- Zufallsnamen: ~70% einfach, ~30% zusammengesetzt (z. B. „Herr Schnurri“, „Tante Tatze“).
- Name max length 24.

### Spezialfähigkeiten
- Basis-Chance: normal 30%, Silber 40%, Gold 50%.
- Wesenbonus auf Gesamtchance + Auswahl: ängstlich +8%/Ausweichen, unruhig +13%/Ausweichen, faul +10%/Standhaft, frech +10%/Unfairer Angriff.
- Texte angepasst: Turbo-Zoomies „Bei Stich: selbst neu angreifen“, Ninja-Sprung „Ausweichen, neuer Angriff mit Stärke +3“, Ausweichen „Weicht aus und greift dann selbst an“.
- Verfressen selten (`weight: 0.12`).
- Neu: Guter Stoffwechsel (Geschwindigkeit +1..+3), Chaos-Sprung (Stärke +2 oder Geschwindigkeit +3 oder Ausdauer +1; nicht-trollig selten 0.20), Weltraumkatze (Entführung, alle würfeln neu; Look: Weltraum-Hintergrund, Alien-Augen, Antennen).

### Accessoires/Optik
- Spraydose größer, deutlicher, Text `COLOR SPRAY`.
- Ghettoblaster größer, 3/4-Ansicht.
- Springmesser/Baseballschläger deutlicher; Hand-Zubehör näher an Pfoten.
- Straßenstreuner: ehemals „Street approved“ umbenannt; Zubehör wirkt in Pfote gehalten.
- Kackehaufen größer + animierte Fliegen.
- Mülltonnen/Mülleimer-Hintergründe detaillierter.

## Wichtige Stellen in `index.html`
- CSS Game Mode: um „Spielmodus: Spielkarten-Ansicht“.
- Steckbrief: `renderSteckbrief`.
- Namen: `SIMPLE_CAT_NAMES`, `COMPOUND_TITLES`, `COMPOUND_CORES`, `randomCatName`.
- Abilities: `ALL_ABILITIES`, `rollAbility`.
- Audio: `computeAudioProfile`, `playPurr`, `playMeow`.
- Interaktion: Petting/Pointer-Handler im Streicheln-Block, `isInCatZone`.
- SVG: `buildSVG`, `drawAccessory`, `renderBackground`, Mund mit `mouth-open/mouth-closed`.


## Notiz / später
- Ggf. später **eigenes öffentliches Update-Repo** anlegen (Code kann privat bleiben, Updates müssen für die App/Handys ohne Login erreichbar sein).
- Die feste Update-URL ist zentral in `UPDATE_URL.txt` (wird von der App gelesen; Fallback in `serve_dual.py`). Repo-Remote: `https://github.com/couchpotatoegames/MightyCats.git`, Update-URL: `https://github.com/couchpotatoegames/MightyCats/releases/latest/download/mightycats-app.zip`.
- Umzug später: neue `.../releases/latest/download/mightycats-app.zip`-URL in `UPDATE_URL.txt` eintragen und als Update ausliefern. Bereits aktualisierte Geräte folgen dann der neuen URL; alte/geflashte Factory-Images mit alter URL brauchen die Umstellung einmal über die alte URL oder per Neu-Flash.
