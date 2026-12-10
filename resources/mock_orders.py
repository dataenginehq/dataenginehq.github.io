"""Tiny mock order API for failure testing. Python 3 standard library only.

POST /orders            -> 201, stores the order
POST /orders?fail=503   -> stores the order, then answers 503 (commit, then failure)
POST /orders?slow=40    -> stores the order, then waits 40 seconds before answering
GET  /orders            -> lists everything stored, so you can count duplicates
"""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ORDERS = []


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlparse(self.path).path == "/orders":
            self._send(200, {"count": len(ORDERS), "orders": ORDERS})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/orders":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) or b"{}"
        try:
            order = json.loads(raw)
        except ValueError:
            return self._send(400, {"error": "invalid JSON"})
        ORDERS.append(order)  # the write happens first...
        query = parse_qs(url.query)
        if "slow" in query:
            time.sleep(float(query["slow"][0]))
        if query.get("fail") == ["503"]:
            return self._send(503, {"error": "service unavailable"})  # ...then the caller sees a failure
        self._send(201, {"created": True, "count": len(ORDERS)})


if __name__ == "__main__":
    print("Mock order API on http://127.0.0.1:8765")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
