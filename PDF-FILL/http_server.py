#!/usr/bin/env python
"""Ultra-simple HTTP server to serve the DocuMind UI"""

import http.server
import socketserver
from pathlib import Path

PORT = 8000

class MyHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        print(f"[HTTP] GET {self.path}")
        
        if self.path == "/" or self.path == "/index.html":
            ui_path = Path(r"d:\concertIDC\documind\UI\documind-ui.html")
            if ui_path.exists():
                with open(ui_path, 'rb') as f:
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    self.wfile.write(f.read())
                print(f"[HTTP] Served UI file")
                return
        
        self.send_response(404)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b"Not found")

if __name__ == "__main__":
    Handler = MyHandler
    # Allow socket reuse to prevent "Address already in use" errors on Windows
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        print(f"Starting DocuMind Server...")
        print(f"Access at: http://localhost:{PORT}")
        httpd.serve_forever()
