# Fernzugriff: Plan 2 (kostenlos, stabil, ohne eigene Domain)

Ziel: Katzenprojekt auf dem Raspberry Pi (Heimnetz) stabil öffentlich erreichbar machen, **ohne Portfreigabe an der Fritz!Box**.

## Gewählte Variante
- **Tailscale Funnel** (statt Cloudflare-Tunnel mit eigener Domain)
  - Kostenlos, kein Portforwarding nötig
  - Stabile öffentliche URL, typischerweise `https://<pi-name>.<tailnet>.ts.net` (Name vorgegeben, aber fest)
  - Voraussetzung: kostenloser Tailscale-Account
  - Ausgehende Verbindung vom Pi (Tunnel wird vom Pi aufgebaut)

## Wichtige Punkte für die Umsetzung
- Tunnel auf dem Pi als Dienst absichern (z. B. systemd/Autostart mit automatischem Neustart), damit er bei Abbruch/Reboot nicht wieder „zusammenbricht“.
- Lokal läuft das Katzenprojekt als Host im Heimnetz (Port beim Einrichten in Funnel angeben: **8000**).

## Aktueller Betrieb (Raspi)
- **Gerät/Host:** `pi@192.168.178.24` (`raspberrypi.fritz.box`)
- **Projektpfad auf dem Pi:** `/home/pi/katzen-generator/`
- **Auslieferung:** `python3 /home/pi/katzen-generator/serve_dual.py` (Port **8000**, lauscht auf `:::8000`)
- **URLs im Heimnetz:**
  - `http://192.168.178.24:8000/` (direkt, HTTP 200)
  - `http://raspberrypi.fritz.box:8000/`
  - `http://192.168.178.24/` (Port 80, leitet weiter per HTTP 302)

## Offene Infos für die konkrete Einrichtung
- Tailscale auf dem Pi installieren/anmelden und Funnel für den Dienst/Port **8000** aktivieren.

## Rechtliches (zur Beachtung beim öffentlichen Betrieb)
- Google Fonts werden aktuell extern geladen (`index.html`) → datenschutzfreundlicher lokal einbinden/entfernen.
- Server-/Zugriffslogs und Verarbeitung durch Tunnel-Anbieter beachten; Impressum/Datenschutzerklärung je nach tatsächlicher Nutzung prüfen.
