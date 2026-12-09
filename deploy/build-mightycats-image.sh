#!/usr/bin/env bash
set -euo pipefail

# Build a finished MightyCats Raspberry Pi image (no first-boot setup).
#
# Requirements (run on a Linux host): sudo, losetup, sfdisk, parted, mkfs.vfat,
# mkfs.ext4, mount, rsync, openssl (or python3), xz optional.
#
# Usage:
#   sudo ./deploy/build-mightycats-image.sh \
#     --base ~/Downloads/2024-xx-xx-raspios-bookworm-armhf-lite.img.xz \
#     --out  ./out/mightycats-raspios-armhf.img
#
# The resulting image is 6 GB, ready to flash. It contains:
# - Pi OS Lite armhf (Zero W + Pi 3B+ compatible)
# - MightyCats app + service
# - LAN eth0 DHCP, hostname mightycats(.local)
# - SSH enabled (pi / raspberry) on LAN + AP
# - WLAN AP: MightyCats / miaumiau (10.10.0.1/24), captive portal
# - Port 80 -> 8000 redirect (no :8000 needed)
# - Read-only root overlay (systemd.volatile=overlay) + 512 MB persistent RW data partition

BASE=""
OUT=""
WORK=""
SIZE_GB=6
DATA_MB=512
APP_SRC=""
HOSTNAME_NAME="mightycats"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --base) BASE="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --work) WORK="$2"; shift 2;;
    --app-src) APP_SRC="$2"; shift 2;;
    --size-gb) SIZE_GB="$2"; shift 2;;
    --data-mb) DATA_MB="$2"; shift 2;;
    -h|--help) sed -n '2,35p' "$0"; exit 0;;
    *) echo "Unknown arg: $1" >&2; exit 2;;
  esac
done

if [[ -z "$BASE" || -z "$OUT" ]]; then
  echo "Usage: sudo $0 --base <raspios-armhf-lite.img[.xz]> --out <mightycats.img> [--app-src <katzen-generator-dir>]" >&2
  exit 2
fi
if [[ $EUID -ne 0 ]]; then
  echo "Run as root (sudo)." >&2
  exit 1
fi

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO_DIR=$(cd -- "$SCRIPT_DIR/.." && pwd)
APP_SRC=${APP_SRC:-$REPO_DIR}
OUT=$(realpath -m "$OUT")
BASE=$(realpath -m "$BASE")
WORK=${WORK:-$(mktemp -d /tmp/mightycats-build.XXXXXX)}
mkdir -p "$WORK" "$(dirname "$OUT")"

log() { echo "[mightycats-build] $*"; }
cleanup() {
  set +e
  if mountpoint -q "$WORK/root"; then umount "$WORK/root/boot/firmware" 2>/dev/null || umount "$WORK/root/boot" 2>/dev/null || true; umount "$WORK/root"; fi
  if mountpoint -q "$WORK/boot"; then umount "$WORK/boot"; fi
  if [[ -n "${LOOPDEV:-}" ]]; then losetup -d "$LOOPDEV" 2>/dev/null || true; fi
}
trap cleanup EXIT

# 1) Prepare base image
IMG="$WORK/base.img"
if [[ "$BASE" == *.xz ]]; then
  log "Decompressing base image..."
  xz -dc "$BASE" > "$IMG"
else
  log "Copying base image..."
  cp "$BASE" "$IMG"
fi

log "Resizing image to ${SIZE_GB}GB..."
truncate -s "${SIZE_GB}G" "$IMG"

# 2) Repartition: keep p1 boot, grow p2 root, add p3 data (512M)
log "Partitioning (boot + root + ${DATA_MB}MB data)..."
# read existing partition start sectors
P1_START=$(sfdisk -J "$IMG" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["partitiontable"]["partitions"][0]["start"])')
P2_START=$(sfdisk -J "$IMG" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["partitiontable"]["partitions"][1]["start"])')
SECTOR_SIZE=$(sfdisk -J "$IMG" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["partitiontable"]["sectorsize"])')
TOTAL_SECTORS=$(( SIZE_GB * 1024 * 1024 * 1024 / SECTOR_SIZE ))
DATA_SECTORS=$(( DATA_MB * 1024 * 1024 / SECTOR_SIZE ))
P3_START=$(( TOTAL_SECTORS - DATA_SECTORS - 2048 ))
P2_END=$(( P3_START - 1 ))
# align P3_START down to MiB
P3_START=$(( (P3_START / 2048) * 2048 ))
P2_END=$(( P3_START - 1 ))

sfdisk "$IMG" <<EOF
label: dos
unit: sectors

${P1_START},$((P2_START-P1_START)),c,*
${P2_START},$((P2_END-P2_START+1)),83
${P3_START},,83
EOF

LOOPDEV=$(losetup --find --show -P "$IMG")
log "Loop device: $LOOPDEV"
sleep 1

BOOTDEV="${LOOPDEV}p1"
ROOTDEV="${LOOPDEV}p2"
DATADEV="${LOOPDEV}p3"

log "Checking/resizing root filesystem..."
e2fsck -fy "$ROOTDEV" || true
resize2fs "$ROOTDEV"

log "Creating data filesystem (label=MIGHTYCATS-DATA)..."
mkfs.ext4 -F -L MIGHTYCATS-DATA "$DATADEV"
mkdir -p "$WORK/data"
mount "$DATADEV" "$WORK/data"
mkdir -p "$WORK/data/app/releases" "$WORK/data/app/inbox"
cat > "$WORK/data/README.txt" <<'D'
MightyCats persistent data partition.
Stored here: cat names / collections / app updates. System root is read-only overlay.
D
chown -R 1000:1000 "$WORK/data" || true
# pi uid/gid 1000
chown -R 1000:1000 "$WORK/data" || true
umount "$WORK/data"

mkdir -p "$WORK/root" "$WORK/boot"
mount "$ROOTDEV" "$WORK/root"
if [[ -d "$WORK/root/boot/firmware" ]]; then
  mount "$BOOTDEV" "$WORK/root/boot/firmware"
else
  mkdir -p "$WORK/root/boot"
  mount "$BOOTDEV" "$WORK/root/boot"
fi

ROOT="$WORK/root"
BOOT="$WORK/root/boot/firmware"
[[ -d "$BOOT" ]] || BOOT="$WORK/root/boot"

# helper to install files
install_file() { mkdir -p "$(dirname "$2")"; cp "$1" "$2"; }

log "Configuring hostname/hosts..."
echo "mightycats" > "$ROOT/etc/hostname"
cat > "$ROOT/etc/hosts" <<EOF
127.0.0.1   localhost
127.0.1.1   mightycats mightycats.local

::1         localhost ip6-localhost ip6-loopback
ff02::1     ip6-allnodes
ff02::2     ip6-allrouters
EOF

log "Enabling SSH and setting pi password (raspberry)..."
# enable ssh
mkdir -p "$ROOT/etc/systemd/system/multi-user.target.wants"
ln -sf /lib/systemd/system/ssh.service "$ROOT/etc/systemd/system/multi-user.target.wants/ssh.service" 2>/dev/null || \
ln -sf /usr/lib/systemd/system/ssh.service "$ROOT/etc/systemd/system/multi-user.target.wants/ssh.service" 2>/dev/null || true
touch "$BOOT/ssh"

# Pre-generate SSH host keys so they persist on the read-only root (no regen on each boot).
# Keys are baked into the image; for a local kiosk this is acceptable.
if command -v ssh-keygen >/dev/null 2>&1; then
  mkdir -p "$ROOT/etc/ssh"
  for t in rsa ecdsa ed25519; do
    if [[ ! -f "$ROOT/etc/ssh/ssh_host_${t}_key" ]]; then
      ssh-keygen -q -N "" -t "$t" -f "$ROOT/etc/ssh/ssh_host_${t}_key" || true
    fi
  done
fi

# ensure user pi exists; set password hash for 'raspberry'
if ! grep -q '^pi:' "$ROOT/etc/passwd"; then
  chroot "$ROOT" /usr/sbin/useradd -m -s /bin/bash -G sudo,adm,dialout,cdrom,audio,video,plugdev,games,users,input,netdev,render pi || \
  echo 'pi:x:1000:1000:,,,:/home/pi:/bin/bash' >> "$ROOT/etc/passwd"
  grep -q '^pi:' "$ROOT/etc/group" || echo 'pi:x:1000:' >> "$ROOT/etc/group"
  mkdir -p "$ROOT/home/pi"
  chown 1000:1000 "$ROOT/home/pi"
fi
# Password hash for 'raspberry' (generated on build host)
PI_HASH=''
if command -v openssl >/dev/null 2>&1; then
  PI_HASH=$(openssl passwd -6 raspberry)
elif command -v python3 >/dev/null 2>&1; then
  PI_HASH=$(python3 -c 'import crypt; print(crypt.crypt("raspberry", crypt.mksalt(crypt.METHOD_SHA512)))' 2>/dev/null || true)
fi
if [[ -z "$PI_HASH" ]]; then
  echo "Could not generate password hash (need openssl or python3 crypt)." >&2
  exit 1
fi
if grep -q '^pi:' "$ROOT/etc/shadow"; then
  python3 - "$ROOT/etc/shadow" "$PI_HASH" <<'PY'
import sys
path, h = sys.argv[1], sys.argv[2]
lines=open(path).read().splitlines()
out=[]
for l in lines:
    if l.startswith('pi:'):
        parts=l.split(':')
        parts[1]=h
        out.append(':'.join(parts))
    else:
        out.append(l)
open(path,'w').write('\n'.join(out)+'\n')
PY
else
  echo "pi:${PI_HASH}:19700:0:99999:7:::" >> "$ROOT/etc/shadow"
fi

log "Installing MightyCats app..."
install -d -o 1000 -g 1000 "$ROOT/home/pi/katzen-generator"
rsync -a --delete \
  --exclude '.git' --exclude 'out' --exclude 'tools/__pycache__' --exclude '.opencode' \
  "$APP_SRC/" "$ROOT/home/pi/katzen-generator/"
# Make sure deploy script itself is included but not required at runtime
chown -R 1000:1000 "$ROOT/home/pi/katzen-generator"
chmod +x "$ROOT/home/pi/katzen-generator/serve_dual.py" || true

log "Installing MightyCats launcher wrapper (supports app updates on data partition)..."
cat > "$ROOT/usr/local/sbin/mightycats-run.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
FACTORY_DIR="/home/pi/katzen-generator"
DATA_DIR="/var/lib/mightycats"
CURRENT_LINK="$DATA_DIR/app/current"
ACTIVE_DIR="$FACTORY_DIR"
SOURCE="factory"

# Prefer update on data partition when valid
if [ -d "$CURRENT_LINK" ] && [ -f "$CURRENT_LINK/serve_dual.py" ]; then
  ACTIVE_DIR="$CURRENT_LINK"
  SOURCE="update"
fi

export MIGHTYCATS_FACTORY_DIR="$FACTORY_DIR"
export MIGHTYCATS_DATA_DIR="$DATA_DIR"
export MIGHTYCATS_SOURCE="$SOURCE"

cd "$ACTIVE_DIR"
exec /usr/bin/python3 "$ACTIVE_DIR/serve_dual.py"
EOF
chmod +x "$ROOT/usr/local/sbin/mightycats-run.sh"

log "Installing systemd service..."
cat > "$ROOT/etc/systemd/system/katzen-generator.service" <<'EOF'
[Unit]
Description=MightyCats Katzen-Generator Webserver
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
ExecStart=/usr/local/sbin/mightycats-run.sh
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
ln -sf /etc/systemd/system/katzen-generator.service "$ROOT/etc/systemd/system/multi-user.target.wants/katzen-generator.service"


log "Configuring NetworkManager AP (MightyCats)..."
mkdir -p "$ROOT/etc/NetworkManager/system-connections" "$ROOT/etc/NetworkManager/dnsmasq-shared.d"
cat > "$ROOT/etc/NetworkManager/system-connections/MightyCats.nmconnection" <<'EOF'
[connection]
id=MightyCats
type=wifi
interface-name=wlan0
autoconnect=true
autoconnect-priority=100

[wifi]
mode=ap
ssid=MightyCats
band=bg
channel=6

[wifi-security]
key-mgmt=wpa-psk
psk=miaumiau

[ipv4]
method=shared
address1=10.10.0.1/24

[ipv6]
method=ignore
EOF
chmod 600 "$ROOT/etc/NetworkManager/system-connections/MightyCats.nmconnection"

# dnsmasq used by NM shared mode: resolve mightycats + captive catch-all to 10.10.0.1
cat > "$ROOT/etc/NetworkManager/dnsmasq-shared.d/mightycat.conf" <<'EOF'
address=/mightycats/10.10.0.1
address=/mightycats.local/10.10.0.1
# captive portal catch-all (AP/shared mode only)
address=/#/10.10.0.1
EOF

log "Configuring LAN (eth0) as DHCP client..."
cat > "$ROOT/etc/NetworkManager/system-connections/eth0-dhcp.nmconnection" <<'EOF'
[connection]
id=eth0-dhcp
type=ethernet
interface-name=eth0
autoconnect=true
autoconnect-priority=10

[ethernet]

[ipv4]
method=auto

[ipv6]
method=auto
addr-gen-mode=default
EOF
chmod 600 "$ROOT/etc/NetworkManager/system-connections/eth0-dhcp.nmconnection"


log "Configuring port 80 -> 8000 redirect and captive portal rules..."
cat > "$ROOT/usr/local/sbin/mightycats-net.sh" <<'EOF'
#!/bin/sh
set -eu

# Port 80 -> 8000 redirect so http://mightycats/ works without :8000
if command -v iptables >/dev/null 2>&1; then
  iptables -t nat -C PREROUTING -p tcp --dport 80 -j REDIRECT --to-ports 8000 2>/dev/null || \
    iptables -t nat -A PREROUTING -p tcp --dport 80 -j REDIRECT --to-ports 8000 || true
  # also for locally generated traffic (optional)
  iptables -t nat -C OUTPUT -o lo -p tcp --dport 80 -j REDIRECT --to-ports 8000 2>/dev/null || \
    iptables -t nat -A OUTPUT -o lo -p tcp --dport 80 -j REDIRECT --to-ports 8000 || true
fi

# Make sure wlan is unblocked for AP mode
rfkill unblock wlan 2>/dev/null || true
EOF
chmod +x "$ROOT/usr/local/sbin/mightycats-net.sh"

cat > "$ROOT/etc/systemd/system/mightycats-net.service" <<'EOF'
[Unit]
Description=MightyCats network rules (port 80 redirect / captive)
After=NetworkManager.service
Wants=NetworkManager.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/mightycats-net.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF
ln -sf /etc/systemd/system/mightycats-net.service "$ROOT/etc/systemd/system/multi-user.target.wants/mightycats-net.service"

log "Configuring Avahi (mightycats.local) on LAN + AP..."
mkdir -p "$ROOT/etc/avahi/services"
cat > "$ROOT/etc/avahi/services/mightycats-http.service" <<'EOF'
<?xml version="1.0" standalone='no'?>
<!DOCTYPE service-group SYSTEM "avahi-service.dtd">
<service-group>
  <name replace-wildcards="yes">MightyCats on %h</name>
  <service>
    <type>_http._tcp</type>
    <port>8000</port>
    <txt-record>path=/</txt-record>
  </service>
</service-group>
EOF
# Ensure avahi uses hostname mightycats
if [[ -f "$ROOT/etc/avahi/avahi-daemon.conf" ]]; then
  python3 - "$ROOT/etc/avahi/avahi-daemon.conf" <<'PY'
import re,sys
path=sys.argv[1]
t=open(path).read()
def setv(key,val):
    global t
    if re.search(r'^#?'+re.escape(key)+r'=',t,re.M):
        t=re.sub(r'^#?'+re.escape(key)+r'=.*', key+'='+val, t, flags=re.M)
    else:
        t=t.replace('[server]', '[server]\n'+key+'='+val,1)
setv('host-name','mightycats')
setv('use-ipv4','yes')
setv('use-ipv6','yes')
# don't restrict interfaces hard; avahi may not start if one is missing
open(path,'w').write(t)
PY
fi
mkdir -p "$ROOT/etc/systemd/system/multi-user.target.wants"
ln -sf /lib/systemd/system/avahi-daemon.service "$ROOT/etc/systemd/system/multi-user.target.wants/avahi-daemon.service" 2>/dev/null || \
ln -sf /usr/lib/systemd/system/avahi-daemon.service "$ROOT/etc/systemd/system/multi-user.target.wants/avahi-daemon.service" 2>/dev/null || true


log "Setting up persistent RW data partition mount (512MB) for app data..."
mkdir -p "$ROOT/var/lib/mightycats"
cat >> "$ROOT/etc/fstab" <<'EOF'

# MightyCats persistent app data (RW). System root is overlayed/read-only.
LABEL=MIGHTYCATS-DATA  /var/lib/mightycats  ext4  defaults,noatime,nofail,x-systemd.device-timeout=5s  0  2
EOF

# Ensure the data dir exists as a mountpoint in overlay upper handling; also give pi access
mkdir -p "$ROOT/var/lib/mightycats/app/releases" "$ROOT/var/lib/mightycats/app/inbox"
chown -R 1000:1000 "$ROOT/var/lib/mightycats" || true
# Also set ownership on the actual data partition contents
chown -R 1000:1000 "$WORK/dataroot" || true

# Symlink for app-friendly path (app can use data/ in repo or this system path)
ln -sfn /var/lib/mightycats "$ROOT/home/pi/katzen-generator/data"

log "Enabling read-only root overlay (systemd volatile overlay) + tmpfs logs..."
# systemd.volatile=overlay gives a tmpfs overlay on / while keeping lower fs intact.
# This is ideal for power-cut safety. Persistent app data lives on /var/lib/mightycats.
CMDLINE_FILE="$BOOT/cmdline.txt"
if [[ -f "$CMDLINE_FILE" ]]; then
  # Determine root PARTUUID from the actual image partition table
  ROOT_PARTUUID=$(blkid -s PARTUUID -o value "$ROOTDEV" 2>/dev/null || true)
  python3 - "$CMDLINE_FILE" "$ROOT_PARTUUID" <<'PY'
import sys
p=sys.argv[1]
root_partuuid=sys.argv[2] if len(sys.argv)>2 else ''
t=open(p).read().strip()
# remove first-boot resize hook (image is already final size)
for bad in [' quiet init=/usr/lib/raspberrypi-sys-mods/firstboot',' init=/usr/lib/raspberrypi-sys-mods/firstboot',' quiet init=/usr/lib/raspi-config/init_resize.sh',' init=/usr/lib/raspi-config/init_resize.sh',' sdhci.debug_quirks2=4']:
    t=t.replace(bad,'')
# remove bare resize keyword (Pi first-boot resize trigger)
parts=t.split()
parts=[x for x in parts if x != 'resize']
t=' '.join(parts)
# fix root=PARTUUID to match actual partition
if root_partuuid:
    import re
    t=re.sub(r'root=PARTUUID=[^ ]+', 'root=PARTUUID='+root_partuuid, t)
if 'systemd.volatile=' not in t:
    t += ' systemd.volatile=overlay'
if 'fsck.repair=yes' not in t:
    t += ' fsck.repair=yes'
# faster boot: no resize, keep rootwait
open(p,'w').write(t.strip()+'\n')
print(t.strip())
PY
else
  echo "cmdline.txt not found at $CMDLINE_FILE" >&2
fi

# volatile journal (logs in RAM)
mkdir -p "$ROOT/etc/systemd/journald.conf.d"
cat > "$ROOT/etc/systemd/journald.conf.d/mightycats.conf" <<'EOF'
[Journal]
Storage=volatile
RuntimeMaxUse=32M
EOF


log "Disabling first-boot/resize services and unnecessary services..."
# disable firstrun/resize/userconf if present
for svc in \
  userconfig.service \
  rpi-resize.service \
  resize2fs_once.service \
  systemd-growfs-root.service \
  apt-daily.service apt-daily.timer \
  apt-daily-upgrade.service apt-daily-upgrade.timer \
  man-db.timer man-db.service \
  apt-daily-upgrade.timer \
  ModemManager.service \
  bluetooth.service hciuart.service \
  triggerhappy.service triggerhappy.socket \
  rpi-eeprom-update.service \
  dphys-swapfile.service \
  keyboard-setup.service \
  console-setup.service \
  systemd-rfkill.service systemd-rfkill.socket \
  regenerate_ssh_host_keys.service \
  sshswitch.service \
; do
  rm -f "$ROOT/etc/systemd/system/multi-user.target.wants/$svc" \
        "$ROOT/etc/systemd/system/timers.target.wants/$svc" \
        "$ROOT/etc/systemd/system/sysinit.target.wants/$svc" || true
done

# Disable swap file creation (power-cut safe / less SD wear)
if [[ -f "$ROOT/etc/dphys-swapfile" ]]; then
  sed -i 's/^CONF_SWAPSIZE=.*/CONF_SWAPSIZE=0/' "$ROOT/etc/dphys-swapfile" || true
fi
rm -f "$ROOT/var/swap" || true

# Keep: NetworkManager, ssh, avahi-daemon, katzen-generator, mightycats-net, systemd-journald
# mask firstboot if present
for f in "$ROOT"/etc/systemd/system/*firstboot* "$ROOT"/usr/lib/raspberrypi-sys-mods/firstboot; do
  [[ -e "$f" ]] || continue
  log "Note: firstboot artifact present: $f"
done

# remove cloud-init / userconf artifacts that might force setup
rm -f "$ROOT"/boot/firmware/userconf* "$ROOT"/boot/userconf* "$ROOT"/boot/firmware/firstrun.sh "$ROOT"/boot/firstrun.sh || true
rm -f "$ROOT"/etc/systemd/system/multi-user.target.wants/userconfig.service || true

# Ensure NetworkManager manages wifi (not dhcpcd/wpa_supplicant conflicts) - on Bookworm NM is default
rm -f "$ROOT/etc/systemd/system/multi-user.target.wants/wpa_supplicant.service" || true
rm -f "$ROOT/etc/systemd/system/multi-user.target.wants/dhcpcd.service" || true

log "Mark image as MightyCats build info..."
APP_VERSION=$(cat "$APP_SRC/VERSION" 2>/dev/null || echo "unknown")
UPDATE_URL=$(cat "$APP_SRC/UPDATE_URL.txt" 2>/dev/null || echo "")
cat > "$ROOT/etc/mightycats-release" <<EOF
NAME=MightyCats
APP_VERSION=$APP_VERSION
IMAGE_BUILD=$(date +%Y-%m-%d)
HOSTNAME=mightycats
AP_SSID=MightyCats
AP_IP=10.10.0.1
LAN=dhcp
SSH=pi:raspberry
DATA_PARTITION=LABEL=MIGHTYCATS-DATA /var/lib/mightycats
UPDATE_URL=$UPDATE_URL
EOF

log "Writing START-HIER.txt to boot partition..."
cat > "$BOOT/START-HIER.txt" <<EOF
MightyCats - START HIER

MightyCats ist ein Katzen-Generator, der auf diesem Raspberry Pi laeuft.
Einfach verbinden und im Browser oeffnen.

VARIANTE A - MightyCats-WLAN (direkt am Pi, kein Internet noetig):
  1. WLAN verbinden:  Name: MightyCats    Passwort: miaumiau
  2. Browser oeffnen:  http://mightycats/
     (oder http://10.10.0.1/)

VARIANTE B - Im Heimnetz (Pi per LAN-Kabel am Router):
  Browser oeffnen:     http://mightycats.local/

Anleitung im Browser: http://mightycats/anleitung.html

WICHTIG:
- Strom einfach abziehen ist ok (System ist abgesichert).
- Update: In der App unter "Info & Update" die Update-URL am Handy oeffnen,
  Paket herunterladen, dann in der App "Update einspielen" und die Datei waehlen.
  (Im MightyCats-WLAN vorher herunterladen, der Pi hat kein Internet.)
- Update-URL: $UPDATE_URL
- Standard-Zugang (SSH, nur lokal): pi / raspberry
EOF

sync
log "Unmounting..."
umount "$BOOTDEV" || true
umount "$ROOTDEV"
losetup -d "$LOOPDEV"
LOOPDEV=""

mv "$IMG" "$OUT"
log "Done: $OUT"
log "Flash with: sudo dd if='$OUT' of=/dev/sdX bs=4M conv=fsync status=progress"
