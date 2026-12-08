#!/usr/bin/env python3
import os
import socket
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit

PORT = 8000
ADDR = "::"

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


class CaptiveHandler(SimpleHTTPRequestHandler):
    def _is_captive_probe(self):
        path = urlsplit(self.path).path
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        # If the client is asking for a known probe path, or for a host that is
        # not this device (dnsmasq wildcard in AP mode), redirect to the app.
        if path in CAPTIVE_PROBE_PATHS:
            return True
        if host and host not in {"localhost", "127.0.0.1", "::1", "raspberrypi", "raspberrypi.fritz.box", "192.168.178.24", "10.10.0.1", "mightycat.local", "mightycat", "mightycat.home.arpa"}:
            # In captive mode, any unknown host should land on Mighty Cats.
            # Allow direct-IP access to known LAN/AP addresses to pass through.
            # If it's a plain HTTP request for some random domain, redirect.
            if not host.endswith(".fritz.box"):
                return True
        return False

    def _redirect_to_app(self):
        target = "http://10.10.0.1:8000/"
        self.send_response(302)
        self.send_header("Location", target)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self._is_captive_probe():
            self._redirect_to_app()
            return
        super().do_GET()

    def do_HEAD(self):
        if self._is_captive_probe():
            self._redirect_to_app()
            return
        super().do_HEAD()

    def log_message(self, fmt, *args):
        # keep logs compact
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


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
