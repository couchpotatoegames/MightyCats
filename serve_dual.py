#!/usr/bin/env python3
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import zipfile
import hashlib
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit

PORT = 8000
ADDR = "::"

# --- MightyCats update/config ---
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_UPDATE_URL = "https://github.com/couchpotatoegames/MightyCats/releases/latest/download/mightycats-app.zip"
DATA_DIR = os.environ.get("MIGHTYCATS_DATA_DIR", "/var/lib/mightycats")
APP_STATE_DIR = os.path.join(DATA_DIR, "app")
RELEASES_DIR = os.path.join(APP_STATE_DIR, "releases")
INBOX_DIR = os.path.join(APP_STATE_DIR, "inbox")
CURRENT_LINK = os.path.join(APP_STATE_DIR, "current")
PREVIOUS_LINK = os.path.join(APP_STATE_DIR, "previous")
FACTORY_DIR = os.environ.get("MIGHTYCATS_FACTORY_DIR", "/home/pi/katzen-generator")


def _read_text(path, default=""):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return default


def _read_version(dirpath):
    v = _read_text(os.path.join(dirpath, "VERSION"), "")
    return v or "unbekannt"


def _factory_version():
    v = _read_text(os.path.join(FACTORY_DIR, "VERSION"), "")
    if not v:
        v = _read_text(os.path.join(APP_DIR, "VERSION"), "")
    return v or "unbekannt"


def _update_url():
    # Prefer URL shipped with the active app; fall back to default constant.
    u = _read_text(os.path.join(APP_DIR, "UPDATE_URL.txt"), "")
    return u or DEFAULT_UPDATE_URL


def _source():
    src = os.environ.get("MIGHTYCATS_SOURCE", "").strip().lower()
    if src in ("factory", "update"):
        return src
    try:
        cur = os.path.realpath(CURRENT_LINK)
        app = os.path.realpath(APP_DIR)
        if cur and app == cur:
            return "update"
    except Exception:
        pass
    return "factory"


def _is_safe_name(name):
    if not name or name.startswith("/"):
        return False
    parts = name.replace("\\", "/").split("/")
    return not any(p in ("", ".", "..") for p in parts)


def _find_package_root(extract_dir):
    # Accept zip with files at root or a single top-level folder.
    entries = [e for e in os.listdir(extract_dir) if not e.startswith("__MACOSX")]
    if not entries:
        return None
    root = extract_dir
    if len(entries) == 1:
        one = os.path.join(extract_dir, entries[0])
        if os.path.isdir(one):
            root = one
    if os.path.isfile(os.path.join(root, "index.html")) and os.path.isfile(os.path.join(root, "serve_dual.py")):
        return root
    # search one level deeper
    for e in entries:
        p = os.path.join(extract_dir, e)
        if os.path.isdir(p) and os.path.isfile(os.path.join(p, "index.html")) and os.path.isfile(os.path.join(p, "serve_dual.py")):
            return p
    return None


def _verify_sha256sums(root):
    sums_path = os.path.join(root, "SHA256SUMS")
    if not os.path.isfile(sums_path):
        return True, "no SHA256SUMS (skipped)"
    with open(sums_path, "r", encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]
    for line in lines:
        parts = line.split()
        if len(parts) < 2:
            continue
        expected = parts[0].lower()
        name = parts[-1].lstrip("*")
        if not _is_safe_name(name):
            return False, "invalid name in SHA256SUMS: %r" % (name,)
        target = os.path.join(root, name)
        if not os.path.isfile(target):
            return False, "missing file listed in SHA256SUMS: %s" % name
        h = hashlib.sha256()
        with open(target, "rb") as bf:
            for chunk in iter(lambda: bf.read(1024 * 1024), b""):
                h.update(chunk)
        if h.hexdigest().lower() != expected:
            return False, "checksum mismatch: %s" % name
    return True, "ok"


def _data_dir_available():
    try:
        os.makedirs(APP_STATE_DIR, exist_ok=True)
        os.makedirs(RELEASES_DIR, exist_ok=True)
        os.makedirs(INBOX_DIR, exist_ok=True)
        test = os.path.join(APP_STATE_DIR, ".write-test")
        with open(test, "w") as f:
            f.write("ok")
        os.remove(test)
        return True, ""
    except Exception as e:
        return False, str(e)


def _link_target(path):
    try:
        if os.path.islink(path) or os.path.exists(path):
            return os.path.realpath(path)
    except Exception:
        pass
    return ""


def _status_payload():
    ok, err = _data_dir_available()
    current_target = _link_target(CURRENT_LINK)
    previous_target = _link_target(PREVIOUS_LINK)
    return {
        "ok": True,
        "version": _read_version(APP_DIR),
        "source": _source(),
        "update_url": _update_url(),
        "app_dir": APP_DIR,
        "data_dir": DATA_DIR,
        "data_available": ok,
        "data_error": err,
        "factory_version": _factory_version(),
        "has_previous": bool(previous_target),
        "current_release": os.path.basename(current_target) if current_target else "",
        "previous_release": os.path.basename(previous_target) if previous_target else "",
    }


def _schedule_restart(delay=1.0):
    def _do():
        time.sleep(delay)
        os._exit(0)
    t = threading.Thread(target=_do, daemon=True)
    t.start()


def _safe_extract_zip(zip_path, dest_dir):
    with zipfile.ZipFile(zip_path) as z:
        infos = z.infolist()
        total = 0
        for info in infos:
            name = info.filename.replace("\\", "/")
            if not name or name.endswith("/"):
                continue
            if name.startswith("/") or ".." in name.split("/"):
                raise ValueError("unsafe path in zip: %r" % (info.filename,))
            total += info.file_size
            if total > 200 * 1024 * 1024:
                raise ValueError("zip too large")
        z.extractall(dest_dir)


def _atomic_symlink(target, link_path):
    tmp = link_path + ".tmp"
    try:
        if os.path.lexists(tmp):
            os.remove(tmp)
    except Exception:
        pass
    os.symlink(target, tmp)
    os.replace(tmp, link_path)

CAPTIVE_PROBE_PATHS = {
    "/generate_204",
    "/gen_204",
    "/hotspot-detect.html",
    "/library/test/success.html",
    "/connecttest.txt",
    "/redirect",
    "/ncsi.txt",
    "/success.txt",
}

# Hosts that should be served directly (no captive redirect).
KNOWN_HOSTS = {
    "localhost",
    "127.0.0.1",
    "::1",
    "mightycats",
    "mightycats.local",
    "mightycats.home.arpa",
    "10.10.0.1",
    # legacy/dev names
    "raspberrypi",
    "raspberrypi.fritz.box",
    "raspberrypi.local",
    "mightycat.local",
    "mightycat",
}


def _canonical_target(host_header):
    """Return the canonical app URL (no port) for redirects/captive portal."""
    host = (host_header or "").split(":")[0].lower()
    # In the AP/captive context we prefer the friendly name.
    if host in {"10.10.0.1", "mightycats", "mightycats.local", "mightycats.home.arpa", ""}:
        return "http://mightycats/"
    # On LAN keep the requested host (e.g. mightycats.local or a DHCP IP).
    return "http://%s/" % host


class CaptiveHandler(SimpleHTTPRequestHandler):
    def _is_captive_probe(self):
        path = urlsplit(self.path).path
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        # Known captive-probe paths always trigger redirect.
        if path in CAPTIVE_PROBE_PATHS:
            return True
        if not host:
            return False
        if host in KNOWN_HOSTS:
            return False
        # Allow direct access by IP (LAN DHCP address etc.).
        try:
            socket.inet_pton(socket.AF_INET, host)
            return False
        except OSError:
            pass
        try:
            socket.inet_pton(socket.AF_INET6, host.strip("[]"))
            return False
        except OSError:
            pass
        # Allow local/mdns/fritz hostnames; everything else is captive-portal.
        if host.endswith(".local") or host.endswith(".fritz.box") or host.endswith(".home.arpa"):
            return False
        return True

    def _redirect_to_app(self):
        target = _canonical_target(self.headers.get("Host"))
        self.send_response(302)
        self.send_header("Location", target)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self, limit=200 * 1024 * 1024):
        length = int(self.headers.get("Content-Length") or 0)
        if length < 0 or length > limit:
            raise ValueError("Upload zu groß")
        return self.rfile.read(length)

    def _handle_update_status(self):
        self._send_json(200, _status_payload())

    def _handle_update_apply(self):
        try:
            ok, err = _data_dir_available()
            if not ok:
                self._send_json(503, {"ok": False, "error": "Datenpartition nicht beschreibbar: %s" % err})
                return
            body = self._read_body()
            if not body:
                self._send_json(400, {"ok": False, "error": "Leere Datei"})
                return
            ts = time.strftime("%Y%m%d-%H%M%S")
            inbox_path = os.path.join(INBOX_DIR, "upload-%s.zip" % ts)
            with open(inbox_path, "wb") as f:
                f.write(body)

            work = tempfile.mkdtemp(prefix="extract-", dir=INBOX_DIR)
            try:
                _safe_extract_zip(inbox_path, work)
                root = _find_package_root(work)
                if not root:
                    raise ValueError("Ungültiges Paket: index.html/serve_dual.py nicht gefunden")
                sums_ok, sums_msg = _verify_sha256sums(root)
                if not sums_ok:
                    raise ValueError("Prüfung fehlgeschlagen: %s" % sums_msg)
                version = _read_version(root)
                safe_ver = "".join(c for c in version if c.isalnum() or c in ".-_") or ("v" + ts)
                release_name = "%s-%s" % (safe_ver, ts)
                target = os.path.join(RELEASES_DIR, release_name)
                if os.path.exists(target):
                    shutil.rmtree(target)
                shutil.copytree(root, target)

                # record manifest
                manifest = {
                    "version": version,
                    "installed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "source_zip": os.path.basename(inbox_path),
                    "checksum": sums_msg,
                }
                with open(os.path.join(target, ".install-manifest.json"), "w", encoding="utf-8") as mf:
                    json.dump(manifest, mf, ensure_ascii=False, indent=2)

                prev = _link_target(CURRENT_LINK)
                if prev and os.path.realpath(prev) != os.path.realpath(target):
                    _atomic_symlink(prev, PREVIOUS_LINK)
                _atomic_symlink(target, CURRENT_LINK)

                self._send_json(200, {
                    "ok": True,
                    "message": "Update installiert. MightyCats startet neu...",
                    "version": version,
                    "release": release_name,
                    "restart": True,
                })
                _schedule_restart(1.2)
            finally:
                shutil.rmtree(work, ignore_errors=True)
        except zipfile.BadZipFile:
            self._send_json(400, {"ok": False, "error": "Das ist keine gültige ZIP-Datei."})
        except Exception as e:
            self._send_json(400, {"ok": False, "error": str(e)})

    def _handle_update_rollback(self):
        try:
            ok, err = _data_dir_available()
            if not ok:
                self._send_json(503, {"ok": False, "error": "Datenpartition nicht beschreibbar: %s" % err})
                return
            prev = _link_target(PREVIOUS_LINK)
            if not prev or not os.path.isdir(prev):
                self._send_json(400, {"ok": False, "error": "Keine vorherige Version vorhanden."})
                return
            cur = _link_target(CURRENT_LINK)
            _atomic_symlink(prev, CURRENT_LINK)
            if cur:
                _atomic_symlink(cur, PREVIOUS_LINK)
            self._send_json(200, {"ok": True, "message": "Vorherige Version aktiviert. Neustart...", "restart": True})
            _schedule_restart(1.2)
        except Exception as e:
            self._send_json(400, {"ok": False, "error": str(e)})

    def _handle_update_factory(self):
        try:
            ok, err = _data_dir_available()
            if not ok:
                self._send_json(503, {"ok": False, "error": "Datenpartition nicht beschreibbar: %s" % err})
                return
            for p in (CURRENT_LINK, PREVIOUS_LINK):
                try:
                    if os.path.lexists(p):
                        os.remove(p)
                except Exception:
                    pass
            self._send_json(200, {"ok": True, "message": "Werkversion (Factory) aktiv. Neustart...", "restart": True})
            _schedule_restart(1.2)
        except Exception as e:
            self._send_json(400, {"ok": False, "error": str(e)})

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/update/status":
            self._handle_update_status()
            return
        if self._is_captive_probe():
            self._redirect_to_app()
            return
        super().do_GET()

    def do_HEAD(self):
        path = urlsplit(self.path).path
        if path.startswith("/api/"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self._is_captive_probe():
            self._redirect_to_app()
            return
        super().do_HEAD()

    def do_POST(self):
        path = urlsplit(self.path).path
        if path == "/api/update/apply":
            self._handle_update_apply()
            return
        if path == "/api/update/rollback":
            self._handle_update_rollback()
            return
        if path == "/api/update/factory":
            self._handle_update_factory()
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def log_message(self, fmt, *args):
        # keep logs compact
        sys.stderr.write("%s - %s\\n" % (self.address_string(), fmt % args))


class DualHTTPServer(HTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        # allow IPv4-mapped connections on the same socket when supported
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except Exception:
            pass
        super().server_bind()


if __name__ == "__main__":
    import sys
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    httpd = DualHTTPServer((ADDR, PORT), CaptiveHandler)
    print("Serving on [::]:%d" % PORT)
    httpd.serve_forever()
