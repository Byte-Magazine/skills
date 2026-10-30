# channelpost Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** A `channelpost` skill that turns byte-mag.ir articles into Telegram channel posts (premium custom emoji) sent to Saved Messages, then scheduled in @byte_mag on explicit approval.

**Architecture:** `SKILL.md` (Persian, like the sibling skills) drives the workflow; small stdlib-first Python scripts in `scripts/` do scraping, emoji-pack mapping, entity composition and Telegram I/O (Telethon). Pure logic (scrape parsing, composing text+entities) is unit-tested; Telegram I/O is thin.

**Tech Stack:** Python 3.10+, Telethon (only third-party dep), unittest.

**Spec:** conversation design approved 2026-10-30 (see SKILL.md for the contract).

## Global Constraints

- No secrets in the repo: `api_id`, `api_hash`, phone, session, mapping caches live in `~/.config/byte-channelpost/` (override `BYTE_CHANNELPOST_HOME`). Credentials come from env `TG_API_ID`/`TG_API_HASH` or an interactive prompt (`getpass`).
- Fixed packs `SocialEmojis`, `logos_td` in `config/packs.json`; per-mag pack link is a runtime input. Lookup order: per-mag, logos_td, SocialEmojis.
- Nothing is sent to `@byte_mag` without explicit user approval; Saved Messages (`me`) first.
- Entity offsets are UTF-16 code units.

## Review Focus

- Persian text, ZWNJ and emoji with surrogate pairs shift entity offsets → test offsets.
- Emoji name with no mapping → fallback char, reported, never crash.
- Author bio not on site → skill asks, never invents.
- Caption over 1024 chars with image → warn and send image separately.
- Schedule time in the past / without timezone → refuse.

### Task 1: compose.py
**Files:** Create `scripts/compose.py`, `tests/test_compose.py`
**Produces:** `compose(draft: str, resolve: Callable[[str], int|None]) -> dict` returning `{"message": str, "entities": [{"type","offset","length",...}], "missing": [str]}`. Syntax: `[[emoji:name|fallback]]`, `**bold**`, `[text](url)`.
- [ ] Write tests (offsets with Persian text and a surrogate-pair fallback, bold, link, missing emoji), run → fail.
- [ ] Implement, run → pass.

### Task 2: article.py
**Files:** Create `scripts/article.py`, `tests/test_article.py`
**Produces:** `parse_article(html: str, url: str) -> dict` (title, subtitle, author, author_url, tags, cover, date, issue_id, body[list[str]]) and CLI `article.py URL` printing JSON; `issue_ordinal(issue_html) -> str|None`.
- [ ] Tests against a saved fixture snippet; implement with `html.parser`.

### Task 3: tg_common.py, login.py, emoji_pack.py, send.py
**Files:** Create `scripts/tg_common.py`, `login.py`, `emoji_pack.py`, `send.py`, `requirements.txt`
**Produces:** `emoji_pack.py fetch <link>` (download previews + `pack.json` with index, alt emoji, document_id to cache), `emoji_pack.py sheet <pack>` (contact sheet PNG vs. SVGs for visual mapping), `emoji_pack.py resolver` helper `load_resolver(per_mag_pack) -> Callable`; `send.py saved|schedule`.
- [ ] Implement; verify with `python3 -m py_compile` and `--help` (no login in tests).

### Task 4: SKILL.md, references, config, README row, .gitignore
- [ ] Write Persian SKILL.md + references; add README table row; ignore `*.session`.
