"""Shared Telegram plumbing. Secrets are never stored in the repo:
credentials come from env (TG_API_ID, TG_API_HASH) or a prompt; the session file
and emoji caches live under BYTE_CHANNELPOST_HOME (default ~/.config/byte-channelpost)."""
import getpass
import os
import re
from pathlib import Path


def home():
    p = Path(os.environ.get("BYTE_CHANNELPOST_HOME", Path.home() / ".config" / "byte-channelpost"))
    p.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


def credentials():
    api_id = os.environ.get("TG_API_ID") or input("api_id: ").strip()
    api_hash = os.environ.get("TG_API_HASH") or getpass.getpass("api_hash (hidden): ").strip()
    return int(api_id), api_hash


def proxy():
    """TG_PROXY=socks5h://host:port (or socks5/http) -> Telethon proxy tuple; None when unset."""
    url = os.environ.get("TG_PROXY") or os.environ.get("ALL_PROXY")
    if not url:
        return None
    import socks
    from urllib.parse import urlparse

    u = urlparse(url)
    kind = {"socks5": socks.SOCKS5, "socks5h": socks.SOCKS5, "socks4": socks.SOCKS4, "http": socks.HTTP}[u.scheme]
    return (kind, u.hostname, u.port, u.scheme.endswith("h") or u.scheme == "socks5", u.username, u.password)


def client():
    from telethon import TelegramClient

    api_id, api_hash = credentials()
    session = home() / "session"
    c = TelegramClient(str(session), api_id, api_hash, proxy=proxy())
    for f in home().glob("session*"):
        f.chmod(0o600)
    return c


def pack_name(link_or_name):
    """'https://t.me/addemoji/ByteGreen2Emoji' -> 'ByteGreen2Emoji'."""
    m = re.search(r"addemoji/([A-Za-z0-9_]+)", link_or_name)
    return m.group(1) if m else link_or_name.strip()
