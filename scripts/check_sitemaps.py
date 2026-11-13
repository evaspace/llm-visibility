"""Check sitemaps the way Search Console does: HTTP 200, XML content-type, valid XML,
URLs on the same host, sampled URLs answer 200. Exit code 1 if any problem.
Usage: python3 scripts/check_sitemaps.py sites.toml"""
import sys
import urllib.parse
import xml.etree.ElementTree as ET

from common import config_arg, get

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def check(host, url, problems, sample=8, depth=0):
    st, ct, body, _ = get(url)
    if st != 200:
        problems.append(f"{url}: HTTP {st}")
        return 0
    if "xml" not in ct:
        problems.append(f"{url}: content-type {ct!r}, expected XML")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        problems.append(f"{url}: invalid XML ({e})")
        return 0
    locs = [x.text.strip() for x in root.iter(NS + "loc") if x.text]
    if root.tag == NS + "sitemapindex":
        return sum(check(host, x, problems, sample, depth + 1) for x in locs)
    other = [x for x in locs if urllib.parse.urlparse(x).netloc != host]
    if other:
        problems.append(f"{url}: {len(other)} URL(s) on another host, e.g. {other[0]} (Search Console rejects them)")
    for x in locs[:sample]:
        s = get(x)[0]
        if s != 200:
            problems.append(f"{x}: HTTP {s} but listed in {url}")
    return len(locs)


if __name__ == "__main__":
    bad = 0
    for s in config_arg()["site"]:
        p = []
        n = check(s["host"], f"https://{s['host']}/sitemap.xml", p)
        print(f"{s['host']}: {n} URLs" + ("" if p else " OK"))
        for x in p:
            print("  !", x)
        bad += len(p)
    sys.exit(1 if bad else 0)
