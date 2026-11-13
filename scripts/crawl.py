"""Crawl each site (same host, HTML only) and save titles/descriptions/JSON-LD counts to pages.json.
Usage: python3 scripts/crawl.py sites.toml [pages.json]"""
import json
import re
import sys
import urllib.parse
from html.parser import HTMLParser

from common import config_arg, get

SKIP = re.compile(r"\.(png|jpe?g|gif|svg|webp|ico|css|js|pdf|zip|mp[34]|woff2?|json|xml|txt)$|/(api|static|admin|login|logout|auth)(/|$)", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.title, self.desc, self.h1, self._in = [], "", "", "", None

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "meta" and (a.get("name") or "").lower() == "description":
            self.desc = a.get("content") or ""
        if tag in ("title", "h1"):
            self._in = tag

    def handle_endtag(self, tag):
        self._in = None

    def handle_data(self, d):
        if self._in == "title":
            self.title += d
        elif self._in == "h1" and len(self.h1) < 120:
            self.h1 += d


def crawl(host, max_pages=60, skip_extra=None):
    skip_extra = re.compile(skip_extra) if skip_extra else None
    seen, queue, pages = set(), ["/"], []
    while queue and len(pages) < max_pages:
        path = queue.pop(0)
        if path in seen:
            continue
        seen.add(path)
        st, ct, body, final = get(urllib.parse.urljoin(f"https://{host}/", path))
        if st != 200 or "text/html" not in ct or urllib.parse.urlparse(final).netloc != host:
            continue
        html = body.decode("utf-8", "replace")
        p = Page()
        p.feed(html)
        pages.append({"path": urllib.parse.urlparse(final).path or "/", "title": " ".join(p.title.split()),
                      "h1": " ".join(p.h1.split()), "desc": p.desc.strip(), "ldjson": html.count("application/ld+json")})
        for href in p.links:
            u = urllib.parse.urlparse(urllib.parse.urljoin(final, href))
            if u.netloc == host and u.scheme == "https" and not SKIP.search(u.path) \
                    and not (skip_extra and skip_extra.search(u.path)) and u.path not in seen:
                queue.append(u.path)
    return pages


if __name__ == "__main__":
    cfg = config_arg()
    out = sys.argv[2] if len(sys.argv) > 2 else "pages.json"
    opts = cfg.get("crawl", {})
    res = {s["host"]: crawl(s["host"], opts.get("max_pages", 60), opts.get("skip_regex")) for s in cfg["site"]}
    with open(out, "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    for h, ps in res.items():
        print(f"{h}: {len(ps)} pages, {sum(1 for p in ps if not p['desc'])} without description, {sum(1 for p in ps if not p['ldjson'])} without JSON-LD")
