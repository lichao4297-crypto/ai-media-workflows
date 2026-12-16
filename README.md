# ai-media-workflows

A small, self-hosted bridge that sends an article from anywhere into a
WeChat Official Account draft box, without going through a third-party
drafting service. I run it for my own account, and I am its sole maintainer.

The article lands as a draft only. A human still reviews and publishes it
in the WeChat MP backend. Nothing here auto-publishes.

## How it works

```
send_article.py  --POST /push, token header-->  receiver.py (:8899)
                                                      |
                                                      v
                                              push_draft.py
                                                      |
                                                      v
                                   WeChat API -> draft box
```

1. `send_article.py` reads a local article JSON file, base64-encodes the
   cover and any content images, and POSTs them to the bridge.
2. `receiver.py` listens on port 8899, checks the `X-Qiuer-Token` header
   against a token file, writes the article to a temp dir, and calls
   `push_draft.py`.
3. `push_draft.py` fetches a WeChat access token (cached locally), uploads
   the cover as a permanent thumbnail, uploads content images with
   `uploadimg`, and creates the draft with `draft/add`.

All three scripts use only the Python 3 standard library. No dependencies
to install.

## Files

| File | What it is |
| --- | --- |
| `receiver.py` | HTTP receiver on the bridge server (`GET /health`, `POST /push`) |
| `push_draft.py` | Runs on the bridge; talks to the WeChat API and creates the draft |
| `send_article.py` | Client; sends a local article JSON to the receiver |
| `test-article.json` | Example article JSON used to test the channel |
| `test-cover.jpg` | Example cover for the test article |
| `Concat重装包/` | Personal reinstall notes and scripts for the Concat video editor (see below) |

## Setup

### 1. On the bridge server

You need a WeChat Official Account with API access, and a server whose
IP is whitelisted in the MP backend.

```bash
mkdir -p ~/.qiuer-wechat
chmod 700 ~/.qiuer-wechat
```

Create `~/.qiuer-wechat/config.json` (chmod 600, never commit it):

```json
{"appid": "wx...", "secret": "..."}
```

Create a receiver token, also chmod 600:

```bash
head -c 32 /dev/urandom | base64 > ~/.qiuer-wechat/receiver_token
chmod 600 ~/.qiuer-wechat/receiver_token
```

Put `push_draft.py` at `~/push_draft.py` on the bridge (that path is what
`receiver.py` calls), then start the receiver:

```bash
python3 receiver.py
# health check: curl http://127.0.0.1:8899/health
```

Example systemd unit (adapt the paths and user to your server):

```ini
[Unit]
Description=WeChat draft receiver
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/<user>/receiver.py
WorkingDirectory=/home/<user>
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

### 2. On the sending machine

Set the bridge address and token file, then send an article:

```bash
export QIUER_BRIDGE="<bridge-host>:8899"
export QIUER_TOKEN_FILE="$HOME/.qiuer-wechat/receiver_token"
python3 send_article.py test-article.json
```

Check the WeChat side first, without sending an article:

```bash
python3 push_draft.py --check   # on the bridge; verifies token fetch only
```

### Article JSON

```json
{
  "title": "Article title",
  "author": "Author",
  "digest": "Optional summary, up to 120 chars",
  "content_html": "<p>WeChat-filtered HTML.</p>",
  "content_source_url": "",
  "cover_path": "/path/to/cover.jpg",
  "image_paths": ["/path/to/img1.jpg"]
}
```

Limits follow the WeChat API: title up to 64 chars, author up to 8 chars,
digest up to 120 chars. `cover_path` is required; it is uploaded as a
permanent thumbnail. Content images are optional.

## Security

- Credentials live in `~/.qiuer-wechat/config.json` (chmod 600) and the
  receiver token in `~/.qiuer-wechat/receiver_token` (chmod 600). Neither
  file is in this repo, and `.gitignore` covers them plus the token cache.
- The receiver only accepts `POST /push` with a matching
  `X-Qiuer-Token` header. Anything else gets 401 or 404.
- Run the receiver on a private network (in my setup, Tailscale only)
  with no public ingress. Do not expose port 8899 to the internet.
- The bridge IP must be whitelisted in the WeChat MP backend; that is a
  WeChat-side setting, not something in this repo.

## Status

Solo-maintained, in active use since December 2026 for my own WeChat
account. Recent work: the direct receiver channel (December 10, 2026),
which replaced an earlier GitHub-mediated push that took about ten
minutes per article and exposed the draft publicly before publishing.

I do not claim download counts, stars, or other users. If you use this,
open an issue and tell me what broke; that is how I learn what is
actually reusable outside my setup.

## Concat reinstall pack

`Concat重装包/` is not my software. It is my personal reinstall pack for
[Concat](https://github.com/jub0t/Concat) (version 0.2.13): install
scripts, driver notes, SHA256 checklists, and a 50-tool verification
list, so a reinstall after a VM rebuild takes minutes instead of a day.
The pack in this repo contains scripts and checklists only, no installer
binaries; the script downloads the official release and verifies its
SHA256 before installing. See `Concat重装包/使用说明.md` (Chinese).

## Related work (not code in this repo)

These are workflows I run with agent tooling. They are listed here so a
reviewer can see what the bridge is part of, not as claims about this
repo's code:

- X intelligence collector: watches 60+ curated X accounts on a
  45-minute cycle, deduplicates and ranks new posts, and pushes two daily
  digests plus instant alerts for high-heat posts to Telegram.
- AI short-video pipeline: script and storyboard, first-frame image
  generation, per-shot video generation, frame-by-frame review against a
  written checklist, and a unified music pass at merge time.
- Novel production pipeline: a 169,000-character Chinese novel written
  and revised through a multi-agent pipeline, with human final review.

## License

MIT. See `LICENSE`.
