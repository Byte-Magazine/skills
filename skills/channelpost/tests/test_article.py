import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from article import parse_article, issue_ordinal

HTML = """<html><head>
<meta property="og:title" content="تاریخچۀ ISA"/>
<meta property="og:image" content="https://byte-mag.ir/og/a.png"/>
<meta name="description" content="زیرعنوان"/>
<meta property="article:published_time" content="2026-09-17"/>
<meta property="article:author" content="آرش یادگاری"/>
<meta property="article:tag" content="Hardware"/><meta property="article:tag" content="تاریخچه"/>
</head><body><nav><p>منو</p></nav>
<article data-iv="article"><header><h1>تاریخچۀ ISA</h1>
<a data-iv="author" href="/authors/ArashYadegari/"><span>آرش یادگاری</span></a></header>
<div data-iv="ignore"><p>مطالب این شماره</p></div>
<p>بند <b>اول</b> متن.</p><h2>تیتر</h2><p>بند دوم.</p><pre>code()</pre>
</article><footer><p>پاورقی</p></footer></body></html>"""


class ArticleTest(unittest.TestCase):
    def test_parse(self):
        a = parse_article(HTML, "https://byte-mag.ir/mags/00001001/risc-v/")
        self.assertEqual(a["title"], "تاریخچۀ ISA")
        self.assertEqual(a["author"], "آرش یادگاری")
        self.assertEqual(a["author_url"], "https://byte-mag.ir/authors/ArashYadegari/")
        self.assertEqual(a["tags"], ["Hardware", "تاریخچه"])
        self.assertEqual(a["cover"], "https://byte-mag.ir/og/a.png")
        self.assertEqual(a["issue_id"], "00001001")
        self.assertEqual(a["body"], ["بند اول متن.", "تیتر", "بند دوم."])

    def test_issue_ordinal(self):
        self.assertEqual(issue_ordinal("<h1>شماره نهم بایت</h1>"), "نهم")
        self.assertIsNone(issue_ordinal("<h1>x</h1>"))


if __name__ == "__main__":
    unittest.main()
