"""Custom-emoji pack helper.

  emoji_pack.py fetch LINK_OR_NAME     download pack -> HOME/packs/<name>/{pack.json,previews/NNN.webp}
  emoji_pack.py sheet NAME             contact sheets (pack previews, repo SVGs) as PNG, for visual mapping
  emoji_pack.py map NAME key=index ... save HOME/maps/<name>.json  (key -> document_id from pack.json)
  emoji_pack.py show NAME              print saved map
Lookup: load_resolver([per_mag, logos_td, SocialEmojis]) -> callable(name) -> document_id | None
"""
import json
import subprocess
import sys
from pathlib import Path

from tg_common import client, home, pack_name

SVG_DIR_ENV = "BYTE_EMOJI_SVG_DIR"


def _dir(name):
    return home() / "packs" / name


def _map_path(name):
    return home() / "maps" / f"{name}.json"


def load_resolver(names):
    maps = []
    for n in names:
        p = _map_path(pack_name(n))
        if p.exists():
            maps.append(json.loads(p.read_text(encoding="utf-8")))

    def resolve(key):
        for m in maps:
            if key in m:
                return m[key]
        return None

    return resolve


async def fetch(c, link):
    from telethon.tl.functions.messages import GetStickerSetRequest
    from telethon.tl.types import DocumentAttributeCustomEmoji, InputStickerSetShortName

    name = pack_name(link)
    res = await c(GetStickerSetRequest(InputStickerSetShortName(name), hash=0))
    out = _dir(name)
    (out / "previews").mkdir(parents=True, exist_ok=True)
    docs = []
    for i, d in enumerate(res.documents):
        alt = next((a.alt for a in d.attributes if isinstance(a, DocumentAttributeCustomEmoji)), "")
        thumb = await c.download_media(d, str(out / "previews" / f"{i:03d}"), thumb=-1)
        docs.append({"index": i, "document_id": d.id, "alt": alt, "preview": Path(thumb).name if thumb else None})
    (out / "pack.json").write_text(
        json.dumps({"short_name": name, "title": res.set.title, "documents": docs}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"{name}: {len(docs)} emoji saved in {out}")


def sheet(name):
    from PIL import Image, ImageDraw

    pack = json.loads((_dir(name) / "pack.json").read_text(encoding="utf-8"))
    cell, cols = 96, 10
    items = [(d["index"], _dir(name) / "previews" / d["preview"]) for d in pack["documents"] if d["preview"]]
    img = Image.new("RGB", (cols * cell, ((len(items) - 1) // cols + 1) * cell), "white")
    dr = ImageDraw.Draw(img)
    for n, (idx, p) in enumerate(items):
        x, y = (n % cols) * cell, (n // cols) * cell
        try:
            t = Image.open(p).convert("RGBA")
            t.thumbnail((cell - 20, cell - 20))
            img.paste(t, (x + 10, y + 16), t)
        except Exception:
            pass
        dr.text((x + 4, y + 2), str(idx), fill="red")
    out = _dir(name) / "sheet-pack.png"
    img.save(out)
    print(out)
    svg_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    if svg_dir:
        svgs = sorted(svg_dir.glob("*.svg"))
        simg = Image.new("RGB", (cols * cell, ((len(svgs) - 1) // cols + 1) * cell), "white")
        sd = ImageDraw.Draw(simg)
        tmp = _dir(name) / "svg-png"
        tmp.mkdir(exist_ok=True)
        for n, s in enumerate(svgs):
            png = tmp / f"{s.stem}.png"
            subprocess.run(["rsvg-convert", "-w", str(cell - 30), "-h", str(cell - 30), "-o", str(png), str(s)], check=True)
            x, y = (n % cols) * cell, (n // cols) * cell
            t = Image.open(png).convert("RGBA")
            simg.paste(t, (x + 15, y + 8), t)
            sd.text((x + 2, y + cell - 14), s.stem[:14], fill="blue")
        sout = _dir(name) / "sheet-svg.png"
        simg.save(sout)
        print(sout)


def save_map(name, pairs):
    pack = json.loads((_dir(name) / "pack.json").read_text(encoding="utf-8"))
    ids = {d["index"]: d["document_id"] for d in pack["documents"]}
    p = _map_path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    m = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    for pair in pairs:
        key, idx = pair.rsplit("=", 1)
        m[key] = ids[int(idx)]
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"{name}: {len(m)} mapped -> {p}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "fetch":
        with client() as c:
            c.loop.run_until_complete(fetch(c, sys.argv[2]))
    elif cmd == "sheet":
        sheet(pack_name(sys.argv[2]))
    elif cmd == "map":
        save_map(pack_name(sys.argv[2]), sys.argv[3:])
    elif cmd == "show":
        print(_map_path(pack_name(sys.argv[2])).read_text(encoding="utf-8"))
    else:
        sys.exit(__doc__)
