"""Download the public guides from integrationdoctor.com (the author's own site)
and save them as plain-text files in corpus/."""
import html
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://integrationdoctor.com"
OUT = Path(__file__).parent / "corpus"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "guide-assistant-demo/0.1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


class TextExtractor(HTMLParser):
    """Pull headings and paragraphs out of the <article>/<main> element."""

    def __init__(self):
        super().__init__()
        self.depth_skip = 0
        self.in_main = False
        self.parts: list[str] = []
        self.title = ""
        self._tag = ""
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("main", "article"):
            self.in_main = True
        if tag in ("script", "style", "nav", "footer", "svg"):
            self.depth_skip += 1
        if tag in ("h1", "h2", "h3", "p", "li", "pre", "code") and self.in_main and not self.depth_skip:
            if tag != "code" or not self._tag:
                self._flush()
                self._tag = tag

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer", "svg") and self.depth_skip:
            self.depth_skip -= 1
        if tag in ("h1", "h2", "h3", "p", "li", "pre") and self._tag == tag:
            self._flush()

    def handle_data(self, data):
        if self._tag and self.in_main and not self.depth_skip:
            self._buf.append(data)

    def _flush(self):
        text = re.sub(r"\s+", " ", html.unescape("".join(self._buf))).strip()
        if text and self._tag:
            if self._tag == "h1":
                self.title = self.title or text
                self.parts.append(f"# {text}")
            elif self._tag == "h2":
                self.parts.append(f"## {text}")
            elif self._tag == "h3":
                self.parts.append(f"### {text}")
            elif self._tag == "li":
                self.parts.append(f"- {text}")
            else:
                self.parts.append(text)
        self._buf = []
        self._tag = ""


def main() -> int:
    OUT.mkdir(exist_ok=True)
    index = fetch(f"{BASE}/blog")
    slugs = sorted(set(re.findall(r'href="/blog/([a-z0-9][a-z0-9-]+)"', index)))
    slugs = [s for s in slugs if not s.startswith("topic")]
    print(f"{len(slugs)} guides found")
    for slug in slugs:
        page = fetch(f"{BASE}/blog/{slug}")
        ex = TextExtractor()
        ex.feed(page)
        ex._flush()
        body = "\n\n".join(ex.parts)
        if len(body) < 400:
            print(f"skip {slug}: too short ({len(body)} chars)")
            continue
        (OUT / f"{slug}.md").write_text(f"url: {BASE}/blog/{slug}\n\n{body}\n", encoding="utf-8")
        print(f"ok {slug} ({len(body)} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
