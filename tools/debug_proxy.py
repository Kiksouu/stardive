#!/usr/bin/env python3
"""Record what Stardive sends to a local model and what comes back, for debugging.

usage: python tools/debug_proxy.py [--listen 11435] [--upstream http://127.0.0.1:11434] [--out debug-log]

Point Tailscale at it instead of Ollama:  tailscale serve --bg --http 8434 http://127.0.0.1:11435
Each chat request is saved as <out>/<n>-request.txt (instruction and element list), <n>.jpg (the
screenshot) and <n>-reply.txt (the model's lines with timings). Streams pass through unchanged.
Put Tailscale back afterwards:          tailscale serve --bg --http 8434 http://127.0.0.1:11434
"""
import argparse
import base64
import http.server
import json
import os
import socketserver
import time
import urllib.request

args = None
counter = 0


class Handler(http.server.BaseHTTPRequestHandler):
    def _forward(self, body=None):
        global counter
        url = args.upstream + self.path
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        req = urllib.request.Request(url, data=body, headers=headers, method=self.command)
        record = None
        if body and self.path.endswith("/chat/completions"):
            counter += 1
            record = os.path.join(args.out, f"{counter:03d}")
            try:
                payload = json.loads(body)
                lines = [f"model: {payload.get('model')}"]
                for message in payload.get("messages", []):
                    content = message.get("content")
                    if isinstance(content, str):
                        if message.get("role") != "system":
                            lines.append(content)
                        continue
                    for part in content:
                        if part.get("type") == "text":
                            lines.append(part["text"])
                        elif part.get("type") == "image_url":
                            data = part["image_url"]["url"].split(",", 1)[1]
                            with open(record + ".jpg", "wb") as f:
                                f.write(base64.b64decode(data))
                with open(record + "-request.txt", "w", encoding="utf-8") as f:
                    f.write("\n".join(lines))
            except (ValueError, KeyError) as error:
                print("could not parse request:", error)
        start = time.perf_counter()
        try:
            resp = urllib.request.urlopen(req, timeout=300)
        except urllib.error.HTTPError as error:
            resp = error
        self.send_response(resp.status)
        for k, v in resp.headers.items():
            if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        text, first = "", None
        while True:
            chunk = resp.readline()
            if not chunk:
                break
            self.wfile.write(chunk)
            self.wfile.flush()
            line = chunk.decode("utf-8", "replace").strip()
            if record and line.startswith("data:") and line != "data: [DONE]":
                try:
                    for choice in json.loads(line[5:]).get("choices", []):
                        piece = (choice.get("delta") or {}).get("content") or ""
                        if piece and first is None:
                            first = time.perf_counter() - start
                        text += piece
                except ValueError:
                    pass
        total = time.perf_counter() - start
        if record:
            with open(record + "-reply.txt", "w", encoding="utf-8") as f:
                f.write(f"first token {first or total:.2f}s, total {total:.2f}s\n{text}\n")
            print(f"#{counter} first {first or total:.2f}s total {total:.2f}s -> {' | '.join(text.split(chr(10)))[:120]}")

    def do_GET(self):
        self._forward()

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self._forward(self.rfile.read(length))

    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--listen", type=int, default=11435)
    p.add_argument("--upstream", default="http://127.0.0.1:11434")
    p.add_argument("--out", default="debug-log")
    args = p.parse_args()
    os.makedirs(args.out, exist_ok=True)
    print(f"recording on 127.0.0.1:{args.listen} -> {args.upstream}, files in {args.out}")
    Server(("127.0.0.1", args.listen), Handler).serve_forever()
