# MightyCats Pi – Troubleshooting (kurz)

## SD-Karte prüfen (Windows + WSL)

SD in Kartenleser stecken. Boot-Partition erscheint als `E:` (`bootfs`).

Root-Partition (ext4) in WSL mounten (PowerShell als Admin):

```powershell
mountvol E: /P
wsl --mount \\.\PHYSICALDRIVE2 --partition 2 --type ext4
```

Danach in WSL prüfen:

```bash
lsblk
sudo mkdir -p /mnt/mightycats-root
sudo mount /dev/sdX2 /mnt/mightycats-root   # sdX aus lsblk
sudo journalctl -D /mnt/mightycats-root/var/log/journal -n 200 --no-pager
```

Wenn WSL-Sudo nicht verfügbar ist: über Windows/WSL-Admin-Shell arbeiten.

Aushängen:

```powershell
wsl --unmount \\.\PHYSICALDRIVE2
```

## Typische Symptome

- **Bootet ewig / grüne LED blinkt / kein WLAN / kein LAN**
  - SD/Bootproblem oder Dienst hängt beim Start.
  - HDMI+Tastatur an Pi: Bootfehler / `emergency mode` prüfen.
  - Prüfen: `cmdline.txt` auf Boot-Partition (korrekte `root=PARTUUID=...`), Stromversorgung, SD-Karte.

- **Pi im Netz nicht gefunden**
  - Per Windows: `Resolve-DnsName mightycats.local` / `ping`.
  - Bekannte LAN-IP kann sich ändern (DHCP). AP-Modus: `10.10.0.1` im WLAN `MightyCats`.

- **Nach App-Update Seite lädt nicht**
  - Dienst prüfen:
    ```bash
    sudo systemctl status katzen-generator.service --no-pager
    sudo journalctl -u katzen-generator.service -n 120 --no-pager
    python3 -m py_compile /var/lib/mightycats/app/current/serve_dual.py
    ```

## Wichtige Pfade (Pi)

- App aktiv: `/var/lib/mightycats/app/current` (Symlink)
- Factory-App: `/home/pi/katzen-generator`
- Dienst: `katzen-generator.service` (`/usr/local/sbin/mightycats-run.sh`)
- Persistente Daten: `/var/lib/mightycats` (eigene Partition)
- Zeit-Helper: `/usr/local/sbin/mightycats-set-time.sh` (sudoers für `pi`)
- Zeit-Statusdatei: `/var/lib/mightycats/last-time`

## Image-Build Hinweise

- Vor dem Flashen `cmdline.txt` im Image prüfen: `root=PARTUUID=...` muss gesetzt sein (kein `ROOTDEV`-Platzhalter).
- Nach Build prüfen: `cmdline.txt`, `fstab`, Dienstdateien, WLAN-AP (`MightyCats`), SSH.
