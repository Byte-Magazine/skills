"""Login to Telegram. Interactive: `login.py`. Non-interactive (agent-driven, two steps):

  TG_PHONE=+98... login.py request          # sends the code to the Telegram app
  login.py verify CODE                      # 2FA password, if any, via env TG_PASSWORD

The phone_code_hash is kept in HOME (chmod 600) between the two steps.
"""
import json
import os
import sys

from tg_common import client, home


def report(me):
    print(f"logged in as id={me.id} premium={bool(getattr(me, 'premium', False))}")
    if not getattr(me, "premium", False):
        print("WARNING: account is not Telegram Premium; custom emoji will not render.")


async def interactive(c):
    await c.start()
    report(await c.get_me())


async def request(c):
    await c.connect()
    if await c.is_user_authorized():
        return report(await c.get_me())
    phone = os.environ["TG_PHONE"]
    sent = await c.send_code_request(phone)
    f = home() / "pending_login.json"
    f.write_text(json.dumps({"phone": phone, "hash": sent.phone_code_hash}))
    f.chmod(0o600)
    print("code sent; now run: login.py verify CODE")


async def verify(c, code):
    from telethon.errors import SessionPasswordNeededError

    await c.connect()
    p = json.loads((home() / "pending_login.json").read_text())
    try:
        await c.sign_in(p["phone"], code, phone_code_hash=p["hash"])
    except SessionPasswordNeededError:
        await c.sign_in(password=os.environ["TG_PASSWORD"])
    (home() / "pending_login.json").unlink()
    report(await c.get_me())


if __name__ == "__main__":
    c = client()  # not `with client()`: that would start the interactive login
    run = c.loop.run_until_complete
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "request":
            run(request(c))
        elif len(sys.argv) > 2 and sys.argv[1] == "verify":
            run(verify(c, sys.argv[2]))
        else:
            run(interactive(c))
    finally:
        c.disconnect()
