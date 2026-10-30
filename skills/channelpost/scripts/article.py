"""Scrape a byte-mag.ir article page (stdlib only). CLI: article.py URL -> JSON."""
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

ORDINALS = ["اول", "دوم", "سوم", "چهارم", "پنجم", "ششم", "هفتم", "هشتم", "نهم", "دهم",
            "یازدهم", "دوازدهم", "سیزدهم", "چهاردهم", "پانزدهم", "شانزدهم", "هفدهم", "هجدهم", "نوزدهم", "بیستم"]
_TEXT_TAGS = {"p", "h2", "h3", "h4", "li", "blockquote"}
_SKIP_TAGS = {"pre", "script", "style", "figure", "table"}
_VOID = {"img", "br", "meta", "link", "input", "hr"}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "byte-channelpost/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.tags, self.author_href, self.body = {}, [], None, []
        self._in_article = self._past_header = False
        self._stack = []   # open tags inside <article>
        self._skip = 0     # depth counter for ignored subtrees
        self._buf = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key == "article:tag":
                self.tags.append(a.get("content", ""))
            elif key:
                self.meta.setdefault(key, a.get("content", ""))
            return
        if tag == "article" and a.get("data-iv") == "article":
            self._in_article = True
            return
        if not self._in_article:
            return
        if tag == "a" and a.get("data-iv") == "author" and not self.author_href:
            self.author_href = a.get("href")
        if tag in _VOID:
            return
        self._stack.append(tag)
        if self._skip or tag in _SKIP_TAGS or a.get("data-iv") == "ignore":
            self._skip += 1
            self._stack[-1] = (tag, True)
            return
        if self._past_header and tag in _TEXT_TAGS and self._buf is None:
            self._buf = []
            self._stack[-1] = (tag, False, True)

    def handle_endtag(self, tag):
        if tag == "article" and self._in_article and not self._stack:
            self._in_article = False
            return
        if not self._in_article or tag in _VOID or not self._stack:
            return
        top = self._stack.pop()
        if isinstance(top, tuple):
            if top[1]:
                self._skip -= 1
            elif len(top) == 3:
                text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
                if text:
                    self.body.append(text)
                self._buf = None
        if tag == "header":
            self._past_header = True

    def handle_data(self, data):
        if self._buf is not None and not self._skip:
            self._buf.append(data)


def parse_article(html, url):
    p = _Page()
    p.feed(html)
    m = re.search(r"/mags/([^/]+)/", url)
    return {
        "url": url,
        "title": p.meta.get("og:title", ""),
        "subtitle": p.meta.get("og:description") or p.meta.get("description", ""),
        "author": p.meta.get("article:author", ""),
        "author_url": urljoin(url, p.author_href) if p.author_href else None,
        "tags": p.tags,
        "cover": p.meta.get("og:image"),
        "date": p.meta.get("article:published_time"),
        "issue_id": m.group(1) if m else None,
        "body": p.body,
    }


def issue_ordinal(issue_html):
    """Persian ordinal word from the issue page heading ('شماره نهم' -> 'نهم')."""
    m = re.search(r"<h1[^>]*>\s*شماره\s+([^\s<]+)", issue_html)
    return m.group(1) if m and m.group(1) in ORDINALS else None


if __name__ == "__main__":
    url = sys.argv[1]
    data = parse_article(fetch(url), url)
    if data["issue_id"]:
        try:
            data["issue_ordinal"] = issue_ordinal(fetch(urljoin(url, f"/mags/{data['issue_id']}/")))
        except Exception:
            data["issue_ordinal"] = None
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
