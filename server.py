#!/usr/bin/env python3
"""Wandcaster server: serves the phone app + bridge, relays events (SSE)."""
import http.server, socketserver, threading, queue, json, socket, os, sys, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8686
LAN_IP = '127.0.0.1'
clients = []
lock = threading.Lock()

def broadcast(obj):
    with lock:
        for q in list(clients):
            q.put(obj)

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)
    def log_message(self, *a):
        pass
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == '/events':
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            q = queue.Queue()
            with lock:
                clients.append(q)
            try:
                while True:
                    try:
                        obj = q.get(timeout=15)
                        self.wfile.write(('data: ' + json.dumps(obj) + '\n\n').encode())
                    except queue.Empty:
                        self.wfile.write(b': ping\n\n')
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                with lock:
                    try: clients.remove(q)
                    except ValueError: pass
            return
        if path == '/phoneurl':
            body = json.dumps({'url': 'http://' + LAN_IP + ':' + str(PORT) + '/'}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ('/', '') and self.path in ('/', ''):
            self.path = '/index.html'
        if path == '/bridge':
            self.path = '/bridge.html'
        super().do_GET()
    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        n = int(self.headers.get('Content-Length') or 0)
        try: msg = json.loads(self.rfile.read(n) or b'{}')
        except Exception: msg = {}
        msg.setdefault('type', 'cast')
        broadcast(msg)
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'

def main():
    global LAN_IP
    LAN_IP = lan_ip()
    ip = LAN_IP
    url_local = f'http://localhost:{PORT}/bridge'
    url_phone = f'http://{ip}:{PORT}/'
    print()
    print('  WANDCASTER is starting')
    print()
    print('  On this Mac (bridge):  ' + url_local)
    print('  Voice cast (this Mac): http://localhost:%d/voice' % PORT)
    print('  On your iPhone (app):  ' + url_phone)
    print()
    print('  Keep this window open while you cast. Ctrl+C quits.')
    print()
    sys.stdout.flush()
    try:
        import webbrowser
        webbrowser.open(url_local)
    except Exception:
        pass
    with TS(('0.0.0.0', PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
