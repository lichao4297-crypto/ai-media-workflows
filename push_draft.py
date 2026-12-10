#!/usr/bin/env python3
"""Push an article into a WeChat Official Account draft box.

Runs on the Sydney bridge (fixed IP whitelisted in the MP backend).
Credentials live in ~/.qiuer-wechat/config.json (chmod 600), never in this file:
    {"appid": "wx...", "secret": "..."}

Usage:
    python3 push_draft.py article.json
    python3 push_draft.py --check          # verify token fetch only

article.json fields:
    title            (required, <=64 chars)
    content_html     (required, WeChat-filtered HTML)
    cover_path       (required, local jpg/png, uploaded as permanent thumb)
    author           (optional, <=8 chars)
    digest           (optional, <=120 chars)
    content_source_url (optional)
    images           (optional list of local paths; each is uploaded via
                      uploadimg and the returned URL printed for embedding)
"""
import json
import mimetypes
import os
import sys
import time
import urllib.request
import uuid

API = "https://api.weixin.qq.com/cgi-bin"
CONF_DIR = os.path.expanduser("~/.qiuer-wechat")
CONF = os.path.join(CONF_DIR, "config.json")
TOKEN_CACHE = os.path.join(CONF_DIR, "token_cache.json")


def load_conf():
    with open(CONF, encoding="utf-8") as f:
        return json.load(f)


def http_json(url, payload=None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_token(conf):
    if os.path.exists(TOKEN_CACHE):
        try:
            with open(TOKEN_CACHE, encoding="utf-8") as f:
                cache = json.load(f)
            if cache.get("appid") == conf["appid"] and cache.get("expires_at", 0) > time.time() + 300:
                return cache["access_token"]
        except Exception:
            pass
    url = (f"{API}/token?grant_type=client_credential"
           f"&appid={conf['appid']}&secret={conf['secret']}")
    res = http_json(url)
    if "access_token" not in res:
        raise SystemExit(f"token fetch failed: {res}")
    os.makedirs(CONF_DIR, exist_ok=True)
    with open(TOKEN_CACHE, "w", encoding="utf-8") as f:
        json.dump({"appid": conf["appid"], "access_token": res["access_token"],
                   "expires_at": time.time() + res.get("expires_in", 7200)}, f)
    os.chmod(TOKEN_CACHE, 0o600)
    return res["access_token"]


def upload_file(url, path):
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        blob = f.read()
    body = b""
    body += f"--{boundary}\r\n".encode()
    body += (f'Content-Disposition: form-data; name="media"; '
             f'filename="{os.path.basename(path)}"\r\n').encode()
    body += f"Content-Type: {mime}\r\n\r\n".encode()
    body += blob + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    conf = load_conf()
    token = get_token(conf)
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        print("token OK, channel ready")
        return
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        art = json.load(f)

    for img in art.get("images", []):
        res = upload_file(f"{API}/media/uploadimg?access_token={token}", img)
        if "url" not in res:
            raise SystemExit(f"content image upload failed ({img}): {res}")
        print(f"IMAGE {img} -> {res['url']}")

    thumb = upload_file(
        f"{API}/material/add_material?access_token={token}&type=thumb",
        art["cover_path"])
    if "media_id" not in thumb:
        raise SystemExit(f"cover upload failed: {thumb}")

    article = {
        "title": art["title"],
        "author": art.get("author", ""),
        "digest": art.get("digest", ""),
        "content": art["content_html"],
        "content_source_url": art.get("content_source_url", ""),
        "thumb_media_id": thumb["media_id"],
        "need_open_comment": 0,
        "only_fans_can_comment": 0,
    }
    res = http_json(f"{API}/draft/add?access_token={token}",
                    {"articles": [article]})
    if "media_id" not in res:
        raise SystemExit(f"draft add failed: {res}")
    print(f"DRAFT OK media_id={res['media_id']}")


if __name__ == "__main__":
    main()
