"""Turn a post draft into Telegram message text + entities.

Draft syntax:
  [[emoji:name|fallback]]  premium custom emoji (fallback char is what non-premium clients see)
  **bold**
  [text](url)              hyperlink (text may contain the other markers)

Entity offsets/lengths are UTF-16 code units, as Telegram requires.
CLI: compose.py DRAFT_FILE PACKS_MAP... -> JSON on stdout
"""
import json
import re
import sys

_EMOJI = re.compile(r"\[\[emoji:([^|\]]+)\|([^\]]+)\]\]")


def _u16(s):
    return len(s.encode("utf-16-le")) // 2


def _match_bracket(s, i):
    """Index of the ']' closing the '[' at s[i], or -1."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "[":
            depth += 1
        elif s[j] == "]":
            depth -= 1
            if depth == 0:
                return j
    return -1


def _parse(s, resolve, missing):
    out, ents, i = [], [], 0
    pos = 0  # UTF-16 length of `out`

    def emit(text, sub=()):
        nonlocal pos
        for e in sub:
            ents.append({**e, "offset": e["offset"] + pos})
        out.append(text)
        pos += _u16(text)

    while i < len(s):
        m = _EMOJI.match(s, i)
        if m:
            name, fb = m.group(1).strip(), m.group(2)
            doc = resolve(name)
            sub = []
            if doc is None:
                if name not in missing:
                    missing.append(name)
            else:
                sub = [{"type": "custom_emoji", "offset": 0, "length": _u16(fb), "document_id": doc}]
            emit(fb, sub)
            i = m.end()
            continue
        if s.startswith("**", i):
            j = s.find("**", i + 2)
            if j != -1:
                text, sub = _parse(s[i + 2 : j], resolve, missing)
                emit(text, [{"type": "bold", "offset": 0, "length": _u16(text)}] + sub)
                i = j + 2
                continue
        if s[i] == "[":
            j = _match_bracket(s, i)
            if j != -1 and s.startswith("(", j + 1):
                k = s.find(")", j + 2)
                if k != -1:
                    text, sub = _parse(s[i + 1 : j], resolve, missing)
                    link = {"type": "text_url", "offset": 0, "length": _u16(text), "url": s[j + 2 : k]}
                    emit(text, [link] + sub)
                    i = k + 1
                    continue
        emit(s[i])
        i += 1
    return "".join(out), ents


def compose(draft, resolve):
    missing = []
    text, ents = _parse(draft, resolve, missing)
    ents.sort(key=lambda e: (e["offset"], -e["length"]))
    return {"message": text, "entities": ents, "missing": missing}


if __name__ == "__main__":
    from emoji_pack import load_resolver

    draft = open(sys.argv[1], encoding="utf-8").read().strip()
    json.dump(compose(draft, load_resolver(sys.argv[2:])), sys.stdout, ensure_ascii=False, indent=2)
