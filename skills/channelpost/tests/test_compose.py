import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from compose import compose


def u16(s):
    return len(s.encode("utf-16-le")) // 2


class ComposeTest(unittest.TestCase):
    def test_custom_emoji_offsets_after_persian_text(self):
        out = compose("سلام [[emoji:user|👤]] دنیا", lambda n: 111)
        self.assertEqual(out["message"], "سلام 👤 دنیا")
        (e,) = out["entities"]
        self.assertEqual(e, {"type": "custom_emoji", "offset": 5, "length": 2, "document_id": 111})

    def test_offsets_count_utf16_units_of_earlier_emoji(self):
        out = compose("[[emoji:a|👤]][[emoji:b|💻]]", lambda n: {"a": 1, "b": 2}[n])
        self.assertEqual([(e["offset"], e["length"]) for e in out["entities"]], [(0, 2), (2, 2)])

    def test_bold_and_link(self):
        out = compose("**«عنوان»** و [سایت](https://byte-mag.ir)", lambda n: None)
        self.assertEqual(out["message"], "«عنوان» و سایت")
        b, l = out["entities"]
        self.assertEqual((b["type"], b["offset"], b["length"]), ("bold", 0, 7))
        self.assertEqual((l["type"], l["offset"], l["length"], l["url"]), ("text_url", 10, 4, "https://byte-mag.ir"))
        self.assertEqual(u16(out["message"]), 14)

    def test_missing_emoji_keeps_fallback_and_reports(self):
        out = compose("x [[emoji:nope|🤖]]", lambda n: None)
        self.assertEqual(out["message"], "x 🤖")
        self.assertEqual(out["entities"], [])
        self.assertEqual(out["missing"], ["nope"])

    def test_emoji_inside_link_text(self):
        out = compose("[[[emoji:globe|🌐]] Website](https://byte-mag.ir)", lambda n: 7)
        kinds = sorted(e["type"] for e in out["entities"])
        self.assertEqual(kinds, ["custom_emoji", "text_url"])
        link = next(e for e in out["entities"] if e["type"] == "text_url")
        self.assertEqual((link["offset"], link["length"]), (0, u16("🌐 Website")))


if __name__ == "__main__":
    unittest.main()
