"""llm-visibility: make websites easy for search engines and AI assistants to find, read and cite.

    llm-visibility audit example.com                       everything below that only reads, no file needed
    llm-visibility crawl sites.toml pages.json             pages, missing descriptions, missing JSON-LD
    llm-visibility sitemaps sites.toml                     sitemap check
    llm-visibility llms sites.toml pages.json out/         write llms.txt and missing sitemaps
    llm-visibility head sites.toml HOST page.html          add JSON-LD and a meta description
    llm-visibility indexnow sites.toml                     push the sitemap URLs to IndexNow
    llm-visibility report access.log                       AI crawlers and visits from AI chats

A site address works in place of sites.toml for audit, crawl, sitemaps and llms."""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = {"crawl": "crawl", "sitemaps": "check_sitemaps", "llms": "build_llms", "head": "inject_head",
           "indexnow": "indexnow", "report": "ai_report"}


def audit(cfg):
    from check_sitemaps import check
    from common import get
    from crawl import crawl
    total = 0
    for s in cfg["site"]:
        host, problems = s["host"], []
        opts = cfg.get("crawl", {})
        pages = crawl(host, opts.get("max_pages", 60), opts.get("skip_regex"))
        if not pages:
            problems.append(f"https://{host}/ gives no HTML page (offline, or it redirects to another host)")
        for field, label in (("desc", "without meta description"), ("ldjson", "without JSON-LD")):
            missing = [p["path"] for p in pages if not p[field]]
            if missing:
                more = f" and {len(missing) - 5} more" if len(missing) > 5 else ""
                problems.append(f"{len(missing)} of {len(pages)} pages {label}: {', '.join(missing[:5])}{more}")
        urls = check(host, f"https://{host}/sitemap.xml", problems)
        status, kind, _, _ = get(f"https://{host}/llms.txt")
        if status != 200 or "html" in kind:
            problems.append("no llms.txt")
        print(f"{host}: {len(pages)} pages read, {urls} URLs in the sitemap" + ("" if problems else ", nothing to fix"))
        for p in problems:
            print("  !", p)
        total += len(problems)
    return 1 if total else 0


def main():
    sys.path.insert(0, str(HERE))
    name, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if name in ("-h", "--help"):
        print(__doc__)
        return 0
    if name == "audit" and args:
        from common import load
        return audit(load(args[0]))
    if name not in SCRIPTS or not args:
        print(__doc__, file=sys.stderr)
        return 2
    script = HERE / f"{SCRIPTS[name]}.py"
    sys.argv = [f"llm-visibility {name}", *args]
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
