"""Tunnel app for test_sso.py: /stall pauses mid-body, /app.js is a compressible script,
/vscode checks its token like VS Code serve-web >=1.145.3, /redirect is any other app's redirect."""
import http.server
import time
from urllib.parse import parse_qs, urlsplit

STALL = b"x" * 2_000_000
JS = b"console.log('hello');\n" * 2000
TOKEN = "good"


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, status, headers=(), body=b""):
        self.send_response(status)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def vscode(self, url):
        # serve_web.rs request_has_valid_connection_token, then the redirect that strips tkn.
        if parse_qs(url.query).get("tkn") == [TOKEN]:
            return self.reply(302, [("Location", url.path + "?folder=/x"),
                                    ("Set-Cookie", "vscode-cli-secret-half=x; SameSite=Strict; Path=/"),
                                    ("Set-Cookie", f"vscode-tkn={TOKEN}; SameSite=Strict; Path=/")])
        cross = self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")
        if not cross and f"vscode-tkn={TOKEN}" in self.headers.get("Cookie", ""):
            return self.reply(200, [("Content-Type", "text/html")], b"workbench")
        self.reply(403, body=b"Forbidden: missing or invalid connection token")

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/vscode":
            return self.vscode(url)
        if url.path == "/redirect":
            return self.reply(302, [("Location", "/elsewhere"), ("Set-Cookie", "app=1; SameSite=Strict")])
        body, ctype = (STALL, "application/octet-stream") if self.path == "/stall" else (JS, "application/javascript")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        half = len(body) // 2
        self.wfile.write(body[:half])
        if self.path == "/stall":
            time.sleep(8)
        self.wfile.write(body[half:])


http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
