"""Insert or refresh a JSON-LD block (WebApplication + author Person, optional Dataset) and a meta description
(only if the page has none) before </head>. Idempotent: the block lives between <!-- geo-head --> markers.
Safe for Jinja/Django templates (no "{{" or "{%" emitted).
Usage: python3 scripts/inject_head.py sites.toml <host> <file.html> [...]"""
import html
import json
import re
import sys

from common import load

START, END = "<!-- geo-head -->", "<!-- /geo-head -->"


def person(a):
    p = {"@type": "Person", "name": a["name"]}
    for k_cfg, k_ld in (("url", "url"), ("email", "email"), ("job_title", "jobTitle"), ("same_as", "sameAs")):
        if a.get(k_cfg):
            p[k_ld] = a[k_cfg]
    return p


def block(cfg, s, text):
    lds = [{"@context": "https://schema.org", "@type": s.get("type", "WebApplication"), "name": s.get("name", s["host"]),
            "url": f"https://{s['host']}/", "description": s.get("summary", ""), "inLanguage": s["lang"],
            "applicationCategory": s.get("category", "UtilitiesApplication"), "operatingSystem": "Web",
            "isAccessibleForFree": s.get("free", True)}]
    if s.get("free", True):
        lds[0]["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": s.get("currency", "EUR")}
    if cfg.get("author"):
        lds[0]["author"] = person(cfg["author"])
    if s.get("dataset"):
        lds.append({"@context": "https://schema.org", "@type": "Dataset", "isAccessibleForFree": True, **s["dataset"]})
    out = [START]
    if s.get("description") and not re.search(r'<meta\s+name=["\']description["\']', text, re.I):
        out.append(f'<meta name="description" content="{html.escape(s["description"])}">')
    for ld in lds:
        out.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    out.append(END)
    b = "\n".join(out)
    assert "{{" not in b and "{%" not in b
    return b


def inject(cfg, s, path):
    with open(path, encoding="utf-8") as f:
        t = f.read()
    t = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", t, flags=re.S)
    if "</head>" not in t:
        raise SystemExit(f"no </head> in {path}")
    t = t.replace("</head>", block(cfg, s, t) + "\n</head>", 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(t)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    cfg = load(sys.argv[1])
    site = next((s for s in cfg["site"] if s["host"] == sys.argv[2]), None) or sys.exit(f"{sys.argv[2]} not in config")
    for f in sys.argv[3:]:
        inject(cfg, site, f)
        print("ok", f)
