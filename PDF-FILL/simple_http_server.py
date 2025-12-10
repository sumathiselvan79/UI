#!/usr/bin/env python
"""Simple HTTP server for DocuMind UI with detailed logging"""

import http.server
import socketserver
from pathlib import Path
import traceback

PORT = 8000
UI_FILE = r"d:\concertIDC\documind\UI\documind-ui.html"

class DocumindHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            print(f"[{self.client_address[0]}:{self.client_address[1]}] {self.command} {self.path}")
            
            if self.path == "/" or self.path == "/index.html":
                ui_path = Path(UI_FILE)
                if ui_path.exists():
                    try:
                        with open(ui_path, 'rb') as f:
                            content = f.read()
                        
                        self.send_response(200)
                        self.send_header('Content-type', 'text/html; charset=utf-8')
                        self.send_header('Content-Length', len(content))
                        self.end_headers()
                        self.wfile.write(content)
                        print(f"✓ Served UI ({len(content)} bytes)")
                        return
                    except Exception as e:
                        print(f"✗ Error reading file: {e}")
                        traceback.print_exc()
                        self.send_response(500)
                        self.send_header('Content-type', 'text/plain')
                        self.end_headers()
                        self.wfile.write(str(e).encode())
                        return
                else:
                    print(f"✗ UI file not found at {UI_FILE}")
                    self.send_response(404)
                    self.send_header('Content-type', 'text/plain')
                    self.end_headers()
                    self.wfile.write(f"File not found: {UI_FILE}".encode())
                    return
            
            # 404 for other paths
            self.send_response(404)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(b"Not found")
            
        except Exception as e:
            print(f"✗ Unhandled error: {e}")
            traceback.print_exc()
            try:
                self.send_response(500)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(str(e).encode())
            except:
                pass

    def log_message(self, format, *args):
        # Suppress default logging to avoid duplicates
        pass

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    
    try:
        with socketserver.TCPServer(("127.0.0.1", PORT), DocumindHandler) as httpd:
            print(f"═" * 60)
            print(f"  DocuMind UI Server")
            print(f"═" * 60)
            print(f"  Listening on: http://127.0.0.1:{PORT}")
            print(f"  UI file: {UI_FILE}")
            print(f"  Press Ctrl+C to stop")
            print(f"═" * 60)
            httpd.serve_forever()
    except Exception as e:
        print(f"✗ Server error: {e}")
        traceback.print_exc()
