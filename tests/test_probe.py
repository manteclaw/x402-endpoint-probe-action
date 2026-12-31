#!/usr/bin/env python3
"""Fictional local-server tests; no network beyond localhost."""
import base64
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import probe  # noqa: E402

CHALLENGE = {"x402Version": 2, "accepts": [
    {"scheme": "exact", "network": "eip155:8453", "amount": "10000"},
    {"scheme": "exact", "network": "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp",
     "amount": "10000"}]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/paid":
            body = json.dumps(CHALLENGE).encode()
            self.send_response(402)
            self.send_header("PAYMENT-REQUIRED",
                             base64.b64encode(body).decode())
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/paid-bare":
            self.send_response(402)
            self.end_headers()
            self.wfile.write(b"pay up")
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')


def main():
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    r = probe.probe(base + "/paid", 402, True, 5)
    assert r["ok"] and r["accepts_count"] == 2 and len(r["networks"]) == 2, r
    r = probe.probe(base + "/paid-bare", 402, True, 5)
    assert not r["ok"] and r["accepts_count"] == 0, r
    r = probe.probe(base + "/paid-bare", 402, False, 5)
    assert r["ok"], r
    r = probe.probe(base + "/health", 200, False, 5)
    assert r["ok"] and r["status"] == 200, r
    r = probe.probe(base + "/health", 402, True, 5)
    assert not r["ok"], r
    srv.shutdown()
    print("ALL PASS (5)")


if __name__ == "__main__":
    main()
