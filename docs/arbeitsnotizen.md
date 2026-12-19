# MightyCats – Arbeitsnotizen

## Online/Hosting
- Live (GitHub Pages): https://couchpotatoegames.github.io/MightyCats/?t=rBs3Z6CVX3uK6svJAuup77rm
- Anleitung: https://couchpotatoegames.github.io/MightyCats/anleitung.html
- Public-Gate: nur auf öffentlichem Host aktiv (nicht lokal/Pi). Token in URL (`?t=...`), nur Smartphone. Clientseitige Schranke (Testphase/Impressum).
- Update-/Zeit-API/Captive Portal: nur mit `serve_dual.py` (Pi/lokal), nicht auf statischem Hosting. Update-UI in App nur sichtbar wenn `/api/update/status` erreichbar ist.

## Lokaler Start
- Repo: `/home/carsten/katzen-generator`
- Start: `cd /home/carsten/katzen-generator && python3 serve_dual.py` (Port 8000)
- Lokal: http://localhost:8000/ bzw. http://172.21.191.235:8000/

## Spielregeln (Stand)
- 3 Sets à 5 Games à 5 Fights. Strichliste auf Block (Block+Stift nötig).
- Pro Fight Zufallskatze; Zähler in Karte: F (Fight) / G (Game) / S (Set).
- 1 gegen alle, Ansage eines Werts; höchster gewinnt. Geheim: Werte, Gold/Silber-Status, Spezialfähigkeiten.
- Stich: Original-Ansager darf nicht Stich sagen. Wer zuerst „Stich“ sagt, nennt nächsten Wert. Nur Stich-Spieler weiter. Bei weiterem Stich ebenso. Kein Sieger beim letzten Wert -> nicht gewertet.
- Gewinner sagt nächsten Fight an; alle würfeln neu.
- Spezialfähigkeiten freiwillig, außer **Weltraumkatze** und **Verfressen** (Pflicht).

## Werte/Status
- Werte: Gewicht, Geschwindigkeit, Ausdauer, Stärke. Hohes Gewicht begrenzt Tempo.
- Gold/Silber: Status-Plaketten (Barren) im Bild unten links; kein Multiplikator auf Plakette angezeigt.

## Spezialfähigkeiten (wichtig)
- Normale: Power-Pfote, Super-Schnurren, Straßenweisheit (alle Gegner sofort Stärke −2 bis −4), Ninja-Sprung, Turbo-Zoomies, Ausweichen, Standhaft, Unfairer Angriff, Guter Stoffwechsel, Chaos-Sprung.
- Pflicht: Verfressen, Weltraumkatze.
- Goldhalsband (selten): ersetzt Spezialfähigkeit; Bestechung (Katze setzt Runde aus).
- Dreckig/verwahrlost: höchste Schmutzstufe = verwahrlost (sichtbar). Stinkt nur bei dreckig/verwahrlost (nicht bei „weniger sauber“, nicht bei Goldhalsband, nicht bei Weltraumkatzen). Stinkt ersetzt Spezialfähigkeit, optional. Wirkung: alle Katzen mit Ausdauer < 6 scheiden aus. Comic-Stinklinien um Katze (steigen auf/lösen sich). Chance verwahrlost höher als dreckig.
- Kacke-Attacke: selten bei dreckigen Katzen.

## Sonstige Hinweise
- Nasse Katzen (Regen): Tropfen + hängendes Fell.
- Schnee kann liegen bleiben (Boden) im Winter bei Außen-Szenen.
- Dreckflecken bewegen mit Kopf/Schnurren.
- QR-Menü im Online-Modus ausgeblendet.
- Straßenlaterne in Gasse sichtbar.

## Counter/Statistik
- Zugriffs-Counter (Badge im UI, nur für dich sichtbar): https://hits.sh/couchpotatoegames.github.io/MightyCats.svg?view=today-total&style=flat-square&label=Zugriffe&color=ff9fca&labelColor=fff0f7
- Einbau-Stelle: `index.html` (statsBadge, hits.sh)
