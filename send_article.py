#!/usr/bin/env python3
"""Send an article to the bridge receiver, which pushes it to the draft box.

Configuration (no secrets in this file):
    QIUER_BRIDGE      bridge host:port, e.g. "100.64.0.1:8899"
    QIUER_TOKEN_FILE  path to the receiver token file (chmod 600)

Usage:
    python3 send_article.py article.json
    python3 send_article.py --bridge 100.64.0.1:8899 article.json

article.json:
    {title, content_html, cover_path, author?, digest?,
     content_source_url?, image_paths? [..]}
"""
import argparse
import base64
import json
import os
import sys
import urllib.request


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", help="article JSON file")
    parser.add_argument("--bridge", default=os.environ.get("QIUER_BRIDGE"),
                        help="bridge host:port (or QIUER_BRIDGE)")
    parser.add_argument("--token-file",
                        default=os.environ.get("QIUER_TOKEN_FILE"),
                        help="receiver token file (or QIUER_TOKEN_FILE)")
    args = parser.parse_args()
    if not args.bridge:
        raise SystemExit("set --bridge or QIUER_BRIDGE, e.g. 100.64.0.1:8899")
    if not args.token_file:
        raise SystemExit("set --token-file or QIUER_TOKEN_FILE")

    with open(args.article, encoding="utf-8") as f:
        art = json.load(f)
    with open(args.token_file, encoding="utf-8") as f:
        token = f.read().strip()
    payload = {
        "title": art["title"],
        "author": art.get("author", ""),
        "digest": art.get("digest", ""),
        "content_html": art["content_html"],
        "content_source_url": art.get("content_source_url", ""),
        "cover_base64": b64(art["cover_path"]),
        "images_base64": [b64(p) for p in art.get("image_paths", [])],
    }
    req = urllib.request.Request(
        f"http://{args.bridge}/push",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8",
                 "X-Qiuer-Token": token})
    with urllib.request.urlopen(req, timeout=200) as resp:
        print(resp.read().decode("utf-8"))


if __name__ == "__main__":
    main()
