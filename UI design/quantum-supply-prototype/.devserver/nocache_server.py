#!/usr/bin/env python3
"""Static file server that disables all caching, for local prototype preview.

Chromium (and most browsers) apply heuristic caching to any response that
lacks explicit Cache-Control/Expires headers, which is what Python's plain
`http.server` sends. During active development that means an edited CSS/JS
file can keep being served from the browser's disk cache even in a brand
new tab, long before the heuristic freshness window would normally expire.
This subclass adds no-store headers to every response so each navigation
always re-fetches the current file from disk.
"""
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4173
    directory = sys.argv[2] if len(sys.argv) > 2 else "."
    handler = lambda *args, **kwargs: NoCacheHandler(*args, directory=directory, **kwargs)
    HTTPServer(("", port), handler).serve_forever()
