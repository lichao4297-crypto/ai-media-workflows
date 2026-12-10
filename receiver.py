#!/usr/bin/env python3
"""Direct article receiver for the WeChat draft push channel.

Listens on port 8899 (tailnet only in practice: no public ingress).
POST /push  with header  X-Qiuer-Token: <token from ~/.qiuer-wechat/receiver_token>
JSON body: {title, author, digest, content_html, cover_base64,
            content_source_url?, images_base64? [..]}
Responds {"ok": true, "media_id": ...} or {"ok": false, "error": ...}.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer

CONF_DIR = os.path.expanduser("~/.qiuer-wechat")
TOKEN_FILE = os.path.join(CONF_DIR, "receiver_token")
PUSH = os.path.expanduser("~/push_draft.py")


def read_tokens():
    tokens = []
    for name in ("receiver_token", "receiver_token_wb"):
        path = os.path.join(CONF_DIR, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                tokens.append(f.read().strip())
    return tokens


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, {"ok": True})
        else:
            self.reply(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if self.path != "/push":
            return self.reply(404, {"ok": False, "error": "not found"})
        if self.headers.get("X-Qiuer-Token", "") not in read_tokens():
            return self.reply(401, {"ok": False, "error": "bad token"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            with tempfile.TemporaryDirectory() as tmp:
                cover = os.path.join(tmp, "cover.jpg")
                with open(cover, "wb") as f:
                    f.write(base64.b64decode(payload["cover_base64"]))
                images = []
                for i, b64 in enumerate(payload.get("images_base64", [])):
                    p = os.path.join(tmp, f"img{i}.jpg")
                    with open(p, "wb") as f:
                        f.write(base64.b64decode(b64))
                    images.append(p)
                article = {
                    "title": payload["title"],
                    "author": payload.get("author", ""),
                    "digest": payload.get("digest", ""),
                    "content_html": payload["content_html"],
                    "content_source_url": payload.get("content_source_url", ""),
                    "cover_path": cover,
                    "images": images,
                }
                art_path = os.path.join(tmp, "article.json")
                with open(art_path, "w", encoding="utf-8") as f:
                    json.dump(article, f, ensure_ascii=False)
                proc = subprocess.run(
                    [sys.executable, PUSH, art_path],
                    capture_output=True, text=True, timeout=180)
                out = (proc.stdout + proc.stderr).strip()
                if proc.returncode != 0 or "DRAFT OK" not in out:
                    return self.reply(502, {"ok": False, "error": out[-500:]})
                media_id = out.split("media_id=")[-1].strip()
                image_urls = [ln.split(" -> ")[-1] for ln in out.splitlines()
                              if ln.startswith("IMAGE ")]
                self.reply(200, {"ok": True, "media_id": media_id,
                                 "image_urls": image_urls})
        except Exception as exc:
            self.reply(500, {"ok": False, "error": str(exc)[:500]})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8899), Handler).serve_forever()
