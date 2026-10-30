---
name: channelpost
description: Generates Telegram channel posts (with Byte's premium custom emoji packs) for Byte Magazine articles from byte-mag.ir article URLs — scrapes the article, writes a short Persian summary in the channel's fixed post format, sends the posts to the Saved Messages of a Telegram Premium account for review, and (only after explicit approval) schedules them in @byte_mag. Use when asked to make/prepare/schedule the Telegram post (پست کانال تلگرام) for a Byte article or issue.
---

# پست کانال

برای هر مقالهٔ بایت یک پست تلگرامی (خلاصه + لینک‌ها + ایموجی‌های پریمیوم) می‌سازد،
اول در Saved Messages می‌فرستد تا کاربر ببیند، و فقط با اجازهٔ صریح در کانال
`@byte_mag` زمان‌بندی می‌کند.

**کِی فعال شو:** کاربر لینک مقاله(های) `byte-mag.ir/mags/...` را می‌دهد و پست کانال
می‌خواهد.

## قواعد غیرقابل‌مذاکره

- **هیچ رازی در ریپو یا کد نباشد.** `api_id`، `api_hash`، شمارهٔ تلفن، کد ورود،
  رمز دومرحله‌ای و فایل session را هرگز در فایلی داخل ریپو، در دستور شل، یا در
  خروجی چت ننویس. اسکریپت‌ها آن‌ها را از env (`TG_API_ID`, `TG_API_HASH`) یا پرامپت
  می‌گیرند و session را در `~/.config/byte-channelpost/` (قابل‌تغییر با
  `BYTE_CHANNELPOST_HOME`) نگه می‌دارند. مقدارها را از کاربر بخواه تا خودش در
  پرامپت وارد کند (یا با `! export TG_API_ID=...` در همین جلسه تنظیم کند)؛ تو
  مقدارشان را echo/لاگ نکن.
- **ارسال به کانال بدون تأیید صریح ممنوع.** مرحلهٔ ۱ فقط Saved Messages است.
- اسکریپت‌ها را بدون `-I` اجرا کن (`python3 scripts/x.py`)؛ ماژول‌ها از پوشهٔ خودشان import می‌شوند.

## ورودی‌هایی که باید از کاربر بگیری

1. لینک مقاله(ها) (یا لینک شماره برای همهٔ مقاله‌ها).
2. لینک بستهٔ ایموجی **همین شمارهٔ** بایت (هر شماره نسخهٔ خودش را دارد؛
   مثل `https://t.me/addemoji/BytePackPurple2`).
3. `api_id` و `api_hash` اپلیکیشن تلگرام (از my.telegram.org) — فقط اگر هنوز
   login نشده.
4. مشخصات نویسنده برای خط نویسنده (مثلاً «کارشناسی ۱۳۹۹»). در سایت نیست؛
   از کاربر بپرس و **حدس نزن**. پاسخ را در `~/.config/byte-channelpost/authors.json` ذخیره کن تا بار بعد نپرسی.
5. لینک «فایل الکترونیکی» (pdf) شماره. لینک‌های فوتر در `config/footer.json` هست (عمومی).
6. برای دسترسی به تلگرام از پروکسی: `TG_PROXY=socks5h://host:port` (env).

## گردش‌کار

0. **وابستگی:** `pip install -r scripts/requirements.txt` (فقط telethon، و pillow برای نقشهٔ ایموجی).
1. **ورود:** `python3 scripts/login.py` (کاربر باید حساب پریمیوم باشد؛ اگر نبود هشدار می‌دهد).
2. **ایموجی‌ها** (جزئیات: `references/emoji.md`):
   - بستهٔ شماره را `emoji_pack.py fetch` کن؛ بسته‌های ثابت `logos_td` و `SocialEmojis` را هم
     اگر `maps/` شان نیست.
   - با `emoji_pack.py sheet` شیت‌های تصویر را بساز، با نگاه‌کردن به عکس‌ها هر
     SVG پوشهٔ ایموجی‌ها را به ایموجی متناظر بسته وصل کن، و با `emoji_pack.py map`
     ذخیره کن. **نقشه را به کاربر نشان بده و تأیید بگیر.** اگر نقشهٔ بستهٔ
     شمارهٔ قبل هست و ترتیب بسته یکی است، از همان شروع کن.
3. **مقاله:** `python3 scripts/article.py URL` → JSON (عنوان، نویسنده، تگ‌ها،
   متن، `issue_ordinal`).
4. **پیش‌نویس:** طبق `references/qaleb.md` خلاصه و پست را بنویس
   (جای ایموجی‌ها با `[[emoji:name|fallback]]`). هشتگ‌های فارسی را به کاربر نشان بده و تأیید بگیر.
5. **ساخت موجودیت‌ها:** `python3 scripts/compose.py draft.txt <بستهٔ شماره> logos_td SocialEmojis`
   → JSON؛ اگر `missing` خالی نبود، ایموجی جایگزین را به کاربر گزارش بده.
   برای هر پست `{"message","entities","image": null}` (پست مقاله **بدون عکس** است) در یک `posts.json` (در پوشهٔ موقت، نه ریپو) جمع کن.
6. **پیش‌نمایش در Saved Messages:** `python3 scripts/send.py saved posts.json`.
   به کاربر بگو بررسی کند.
7. **زمان‌بندی (فقط پس از اجازه):** بپرس «اجازه می‌دهی در @byte_mag زمان‌بندی کنم؟» و
   زمان هر پست (با منطقهٔ زمانی). فهرست «پست ← زمان» را نشان بده، تأیید صریح بگیر، بعد:
   `python3 scripts/send.py schedule posts.json --peer @byte_mag --at 2026-11-01T18:00+03:30 ... --approved`
   (به تعداد پست‌ها `--at`). اسکریپت زمان گذشته یا بدون منطقه را رد می‌کند.

## حالت dry-run

بدون login: `article.py` + نوشتن پیش‌نویس + `compose.py` با نقشه‌های موجود را اجرا کن و
متن نهایی و ایموجی هر جایگاه را نشان بده. چیزی ارسال نمی‌شود.

## مرجع‌ها

- `references/qaleb.md` — قالب پست و قواعد نگارش خلاصه.
- `references/emoji.md` — بسته‌ها، نقشهٔ SVG ← ایموجی، ترتیب جست‌وجو.
- `config/packs.json` — بسته‌های ثابت (عمومی).
