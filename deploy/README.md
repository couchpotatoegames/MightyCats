# MightyCats Pi Image

Fertiges Raspberry-Pi-OS-Image (Lite, 32-bit armhf) für **Raspberry Pi Zero W** und **Raspberry Pi 3B+**.

## Was das Image macht

- **Fertig vorgebaut**: keine Installation / kein Setup beim ersten Boot.
- **LAN (`eth0` / USB-Ethernet):** DHCP ins Heimnetz.
- **Hostname:** `mightycats` / `mightycats.local` (mDNS/Avahi).
- **Web-App:** `katzen-generator` läuft als systemd-Dienst auf Port 8000.
- **WLAN-AP (immer an):** SSID `MightyCats`, Passwort `miaumiau`, IP `10.10.0.1/24`.
- **Captive-Portal / ohne Port:** Port 80 wird auf 8000 umgeleitet; im AP löst DNS `mightycats` (und Catch-all) zu `10.10.0.1` auf. Deshalb reicht `http://mightycats/` bzw. `http://10.10.0.1/`.
- **SSH:** aktiv auf LAN und AP. User `pi`, Passwort `raspberry`.
- **Strom-abzieh-sicher:** Root-Dateisystem read-only per `systemd.volatile=overlay` (RAM-Overlay), Logs im RAM, kein Swap. Systemzustand bleibt beim Stromziehen sauber.
- **Persistente App-Daten:** separate RW-Partition `LABEL=MIGHTYCATS-DATA` (512 MB) gemountet nach `/var/lib/mightycats` (für Updates / Katzendaten / spätere Kollektion).
- **App-Update-Mechanismus:** eingebaute Update-Funktion in der App (siehe unten).
- **Anleitung:** `anleitung.html` in der App + `START-HIER.txt` auf der Boot-Partition.

## URLs

- LAN: `http://mightycats.local/` (oder DHCP-IP) / `ssh pi@mightycats.local`
- AP: WLAN `MightyCats` (PW `miaumiau`) -> `http://mightycats/` / `http://10.10.0.1/` / `ssh pi@10.10.0.1`
- QR-Codes (beide Varianten): `http://mightycats/qr.html`
- Anleitung: `http://mightycats/anleitung.html`

## Build

Das Build-Skript modifiziert ein Raspberry-Pi-OS-Basisimage offline. Es braucht Linux + Root + Tools (`losetup`, `sfdisk`, `resize2fs`, `mkfs.ext4`, `rsync`, `mount`, `openssl`).

```bash
# 1) Basisimage besorgen (Beispiel)
# Raspberry Pi OS Lite (32-bit, armhf, Bookworm) herunterladen

# 2) Image bauen
sudo ./deploy/build-mightycats-image.sh \
  --base ~/Downloads/raspios-bookworm-armhf-lite.img.xz \
  --out  ./out/mightycats-raspios-armhf.img

# 3) SD flashen
sudo dd if=./out/mightycats-raspios-armhf.img of=/dev/sdX bs=4M conv=fsync status=progress
```

## Partitionen (6 GB)

| Partition | Größe | FS | Zweck |
|---|---:|---|---|
| p1 | 512 MB | vfat | Boot/Firmware + `START-HIER.txt` |
| p2 | ~5.0 GB | ext4 (read-only overlay) | System + Factory-App |
| p3 | 512 MB | ext4 (rw, `MIGHTYCATS-DATA`) | persistente App-Daten + App-Updates |

## App-Update (ohne Reflash)

Die App kann aktualisiert werden, ohne das Image neu zu flashen:

1. Auf dem Handy die **feste Update-URL** öffnen und das Paket `mightycats-app.zip` herunterladen
   (im MightyCats-WLAN vorher herunterladen – der Pi hat kein Internet).
2. Mit MightyCats verbinden, App öffnen → **Info & Update**.
3. `mightycats-app.zip` auswählen → **Update einspielen**.
4. Die App prüft das Paket, installiert es nach `/var/lib/mightycats/app/releases/<version>/`,
   schaltet atomar auf die neue Version um und startet neu.

- **Factory-Fallback:** die im Image ausgelieferte Version bleibt unverändert. „Werkversion“ stellt sie wieder her.
- **Rollback:** „Vorherige Version“ aktiviert das letzte Update.
- **Daten bleiben erhalten:** Updates überschreiben keine Katzendaten.
- **System-Updates:** OS/Netzwerk/Security nur per neuem Image-Reflash. Vor Reflash `/var/lib/mightycats/` sichern.

### Update-Paket bauen & veröffentlichen (GitHub Releases)

Feste URL (in `UPDATE_URL.txt` / App hinterlegt):
`https://github.com/couchpotatoegames/MightyCats/releases/latest/download/mightycats-app.zip`

Paket bauen:

```bash
# Version in VERSION setzen, dann:
python3 -c "$(sed -n '1,120p' /dev/null)" # (oder: make package)
# einfacher:
mkdir -p dist && python3 - <<'PY'
# siehe Makefile target "package" / build-Anweisung im Repo
PY
```

Oder per Makefile: `make package` erzeugt `dist/mightycats-app.zip` (inkl. `SHA256SUMS`).

**Release veröffentlichen:**
1. Repo auf GitHub pushen (`couchpotatoegames/MightyCats`).
2. GitHub → Releases → “Draft a new release”.
3. Tag z. B. `v0.2.0`, Release-Titel setzen.
4. Asset **`mightycats-app.zip`** hochladen (Dateiname exakt so, wegen fester `latest`-URL).
5. Veröffentlichen. Die feste URL zeigt danach automatisch auf dieses Asset.

## Hinweise

- **Pi Zero W LAN:** nur per USB-Ethernet-Adapter.
- **WLAN-Modul:** wird als AP genutzt (Zero W hat nur ein WLAN-Interface). Heimnetz deshalb per LAN.
- **Standardpasswort:** `pi/raspberry` ist bewusst gesetzt; bei Bedarf nach dem Flash ändern.
- Die feste Update-URL steht zentral in `UPDATE_URL.txt` (und als Fallback in `serve_dual.py`).
