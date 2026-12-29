import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ai_report  # noqa: E402
import build_llms  # noqa: E402
import inject_head  # noqa: E402
from common import load  # noqa: E402

CFG = load(ROOT / "examples" / "sites.toml")
SITE = CFG["site"][0]


def test_public_pages_dedup_and_private():
    pages = [{"path": p, "title": "t", "h1": ""} for p in ["/", "/a", "/a.html", "/index.html", "/login", "/b/"]]
    assert [p["path"] for p in build_llms.public_pages(pages)] == ["/", "/a", "/b/"]


def test_llms_contains_questions_api_author():
    t = build_llms.llms(CFG, SITE, [{"path": "/", "title": "Home", "h1": ""}])
    assert t.startswith("# Car Comparator (cars.example.com)")
    assert "- How do I compare two cars?: https://cars.example.com/guide/compare" in t
    assert "openapi" in t and "Jane Doe" in t


def test_inject_idempotent_and_template_safe(tmp_path):
    f = tmp_path / "base.html"
    f.write_text("<html><head><title>{{ title }}</title></head><body></body></html>")
    inject_head.inject(CFG, SITE, f)
    once = f.read_text()
    inject_head.inject(CFG, SITE, f)
    assert f.read_text() == once
    assert once.count("geo-head") == 2 and once.count("application/ld+json") == 2  # WebApplication + Dataset
    assert 'name="description"' in once


def test_inject_keeps_existing_description(tmp_path):
    f = tmp_path / "p.html"
    f.write_text('<head><meta name="description" content="mine"></head>')
    inject_head.inject(CFG, SITE, f)
    assert f.read_text().count('name="description"') == 1


def test_ai_report_parses_caddy_and_combined():
    caddy = '{"request":{"host":"a.com","headers":{"User-Agent":["Mozilla/5.0 ChatGPT-User/1.0"],"Referer":["https://chatgpt.com/"]}}}'
    nginx = '1.2.3.4 - - [13/Nov/2026:10:00:00 +0000] "GET / HTTP/1.1" 200 12 "https://www.perplexity.ai/" "PerplexityBot/1.0"'
    bots, refs = ai_report.report([caddy, nginx, "garbage"])
    assert bots[("a.com", "ChatGPT-User")] == 1 and bots[("?", "PerplexityBot")] == 1
    assert refs[("a.com", "chatgpt.com")] == 1 and refs[("?", "perplexity.ai")] == 1


def test_site_address_instead_of_config():
    for given in ("example.com", "https://example.com/page"):
        assert load(given)["site"] == [{"host": "example.com", "lang": "en", "questions": []}]


def test_audit_lists_problems(monkeypatch, capsys):
    import check_sitemaps
    import cli
    import common
    import crawl
    page = b"<html><head><title>T</title></head><body>hi</body></html>"

    def get(url, **kw):
        return (200, "text/html", page, url) if url == "https://example.com/" else (404, "", b"", url)
    for module in (common, crawl, check_sitemaps):
        monkeypatch.setattr(module, "get", get)
    assert cli.audit(load("example.com")) == 1
    out = capsys.readouterr().out
    assert "1 of 1 pages without meta description: /" in out and "no llms.txt" in out and "sitemap.xml: HTTP 404" in out
