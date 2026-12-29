"""Write <out>/<host>/llms.txt for every site, and <out>/<host>/sitemap.xml for sites whose live sitemap is empty or broken.
Serve them at /llms.txt and /sitemap.xml (see README for Caddy and Nginx snippets).
Usage: python3 scripts/build_llms.py sites.toml pages.json out/"""
import json
import re
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from common import config_arg, get

PRIVATE = re.compile(r"^/(auth|login|register|account|checkout|admin|settings)(/|$)|\.md$")
DEFAULT_USAGE = ("Crawling, indexing, quoting and use in AI answers are allowed. "
                 "Please cite the page URL and keep automated access polite (about 1 request per second).")
LANGS = {"en": "English", "fr": "French", "de": "German", "es": "Spanish", "it": "Italian", "zh": "Chinese", "ru": "Russian", "ja": "Japanese"}


def public_pages(pages):
    paths = {p["path"] for p in pages}
    seen, out = set(), []
    for p in pages:
        clean = p["path"].removesuffix("index.html").removesuffix(".html")
        if p["path"].endswith(".html") and (clean in paths or clean + "/" in paths):
            continue  # x.html duplicates x
        if p["path"] not in seen and not PRIVATE.search(p["path"]):
            seen.add(p["path"])
            out.append(p)
    return out


def llms(cfg, s, pages):
    host = s["host"]
    summary = s.get("summary") or next((p.get("desc") for p in pages if p["path"] == "/"), None) or ""
    lines = [f"# {s.get('name', host)} ({host})", "", f"> {summary}", "",
             f"Site language: {LANGS.get(s['lang'], s['lang'])}."
             + (" Translations: " + " · ".join(f"https://{host}{t}" for t in s["translations"]) if s.get("translations") else ""), ""]
    if s["questions"]:
        lines += ["## Questions this site answers", ""] + [f"- {q}: https://{host}{p}" for q, p in s["questions"]]
    main = [p for p in public_pages(pages) if (p["title"] or p["h1"])][:25]
    if main:
        lines += ["", "## Main pages", ""] + [f"- [{p['title'] or p['h1']}](https://{host}{p['path']})" for p in main]
    if s.get("api"):
        lines += ["", "## Data and API", "", s["api"].strip()]
    a = cfg.get("author")
    if a:
        who = " — ".join(x for x in (a["name"], a.get("url"), a.get("email")) if x)
        lines += ["", "## Author", "", who]
    lines += ["", "## Usage", "", cfg.get("usage", DEFAULT_USAGE)]
    return "\n".join(lines) + "\n"


def sitemap(host, paths):
    today = date.today().isoformat()
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>https://{host}{escape(x)}</loc><lastmod>{today}</lastmod></url>" for x in paths) + "</urlset>\n")


def live_sitemap_ok(host):
    st, ct, body, _ = get(f"https://{host}/sitemap.xml")
    return st == 200 and b"<loc>" in body


if __name__ == "__main__":
    cfg = config_arg()
    pages = json.loads(Path(sys.argv[2]).read_text())
    out = Path(sys.argv[3])
    for s in cfg["site"]:
        d = out / s["host"]
        d.mkdir(parents=True, exist_ok=True)
        ps = pages.get(s["host"], [])
        (d / "llms.txt").write_text(llms(cfg, s, ps))
        if s.get("force_sitemap") or not live_sitemap_ok(s["host"]):
            paths = [p["path"] for p in public_pages(ps)]
            paths += [x for x in s.get("extra_paths", []) if x not in paths]
            (d / "sitemap.xml").write_text(sitemap(s["host"], paths))
            print(s["host"], "llms.txt + sitemap.xml", len(paths), "URLs")
        else:
            print(s["host"], "llms.txt (live sitemap kept)")
