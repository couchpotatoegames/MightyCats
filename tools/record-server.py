#!/usr/bin/env python3
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SAVE_DIR = os.environ.get('MEOW_SAVE_DIR', '/tmp/opencode/mightycat-miaus')
os.makedirs(SAVE_DIR, exist_ok=True)

class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # serve files from project root
        p = urlparse(path).path
        if p == '/':
            p = '/index.html'
        p = os.path.normpath(p).lstrip('/')
        return os.path.join(ROOT, p)

    def do_POST(self):
        p = urlparse(self.path).path
        if p != '/__save_meow':
            self.send_error(404)
            return
        length = int(self.headers.get('Content-Length', '0'))
        data = self.rfile.read(length)
        name = self.headers.get('X-Filename', 'meow-neu.webm')
        name = os.path.basename(name)
        safe = ''.join(c for c in name.lower() if c.isalnum() or c in '._-').strip('.') or 'meow-neu.webm'
        if not any(safe.endswith(ext) for ext in ('.webm', '.wav', '.ogg', '.mp3')):
            safe += '.webm'
        out = os.path.join(SAVE_DIR, safe)
        base, ext = os.path.splitext(out)
        i = 1
        while os.path.exists(out):
            out = f"{base}-{i}{ext}"
            i += 1
        with open(out, 'wb') as f:
            f.write(data)
        body = json.dumps({'ok': True, 'path': out, 'name': os.path.basename(out)}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8765'))
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'Serving {ROOT} on http://127.0.0.1:{port} (save dir: {SAVE_DIR})')
    server.serve_forever()
