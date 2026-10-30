"""Send composed posts to Saved Messages, or schedule them in a channel.

  send.py saved    POSTS.json
  send.py schedule POSTS.json --peer @byte_mag --at 2026-11-01T18:00+03:30 [--at ...] --approved

POSTS.json: list of {"message","entities","image"(url|path|null)} (compose.py output + image).
`schedule` refuses to run without --approved (the user's explicit go-ahead for that channel),
needs one tz-aware future --at per post, and never sends immediately.
"""
import argparse
import json
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from tg_common import client

PHOTO_CAPTION_LIMIT = 1024
PREMIUM_CAPTION_LIMIT = 2048


def to_entities(raw):
    from telethon.tl import types as t

    out = []
    for e in raw:
        o, n = e["offset"], e["length"]
        if e["type"] == "custom_emoji":
            out.append(t.MessageEntityCustomEmoji(o, n, e["document_id"]))
        elif e["type"] == "bold":
            out.append(t.MessageEntityBold(o, n))
        elif e["type"] == "text_url":
            out.append(t.MessageEntityTextUrl(o, n, e["url"]))
        else:
            raise ValueError(f"unknown entity type {e['type']}")
    return out


def local_image(src):
    if not src:
        return None
    if src.startswith("http"):
        f = Path(tempfile.mkdtemp()) / "cover.png"
        req = urllib.request.Request(src, headers={"User-Agent": "byte-channelpost/1.0"})
        f.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        return str(f)
    return src


def parse_at(values, count):
    if len(values) != count:
        sys.exit(f"need exactly {count} --at values (one per post), got {len(values)}")
    times, now = [], datetime.now(timezone.utc)
    for v in values:
        d = datetime.fromisoformat(v)
        if d.tzinfo is None:
            sys.exit(f"--at {v}: timezone required (e.g. +03:30)")
        if d <= now:
            sys.exit(f"--at {v}: must be in the future")
        times.append(d)
    return times


async def deliver(c, peer, post, limit, schedule=None):
    text, ents, img = post["message"], to_entities(post["entities"]), local_image(post.get("image"))
    kw = {"schedule": schedule} if schedule else {}
    n16 = len(text.encode("utf-16-le")) // 2
    if img and n16 <= limit:
        await c.send_file(peer, img, caption=text, formatting_entities=ents, **kw)
    else:
        if img:
            print(f"caption {n16} > {limit} chars: sending image and text separately")
            await c.send_file(peer, img, **kw)
        await c.send_message(peer, text, formatting_entities=ents, link_preview=False, **kw)


async def main(c, args):
    posts = json.loads(Path(args.posts).read_text(encoding="utf-8"))
    me = await c.get_me()
    limit = PREMIUM_CAPTION_LIMIT if getattr(me, "premium", False) else PHOTO_CAPTION_LIMIT
    if args.mode == "saved":
        for p in posts:
            await deliver(c, "me", p, limit)
        print(f"sent {len(posts)} post(s) to Saved Messages")
    else:
        for p, when in zip(posts, args.times):
            await deliver(c, args.peer, p, limit, schedule=when)
            print(f"scheduled in {args.peer} at {when.isoformat()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["saved", "schedule"])
    ap.add_argument("posts")
    ap.add_argument("--peer")
    ap.add_argument("--at", action="append", default=[])
    ap.add_argument("--approved", action="store_true")
    args = ap.parse_args()
    if args.mode == "schedule":
        if not (args.approved and args.peer):
            sys.exit("schedule needs --peer and --approved (explicit user approval for that channel)")
        args.times = parse_at(args.at, len(json.loads(Path(args.posts).read_text(encoding="utf-8"))))
    with client() as c:
        c.loop.run_until_complete(main(c, args))
