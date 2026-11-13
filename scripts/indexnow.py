"""Submit every URL of every site's sitemap to IndexNow (Bing, Yandex, Seznam, Naver, Yep...).
The key file https://<host>/<key>.txt must return the key. Usage: python3 scripts/indexnow.py sites.toml"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET

from common import config_arg, get

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def locs(url):
    st, _, body, _ = get(url)
    if st != 200:
        raise RuntimeError(f"{url}: HTTP {st}")
    root = ET.fromstring(body)
    out = [x.text.strip() for x in root.iter(NS + "loc") if x.text]
    return [u for s in out for u in locs(s)] if root.tag == NS + "sitemapindex" else out


if __name__ == "__main__":
    cfg = config_arg()
    key = cfg.get("indexnow", {}).get("key")
    if not key:
        sys.exit("set [indexnow] key in the config")
    for s in cfg["site"]:
        h = s["host"]
        if get(f"https://{h}/{key}.txt")[2].strip() != key.encode():
            print(h, f"skipped: https://{h}/{key}.txt does not return the key")
            continue
        try:
            urls = [u for u in locs(f"https://{h}/sitemap.xml") if u.startswith(f"https://{h}/")]
        except Exception as e:
            print(h, "sitemap error:", e)
            continue
        for i in range(0, len(urls), 10000):
            body = json.dumps({"host": h, "key": key, "keyLocation": f"https://{h}/{key}.txt", "urlList": urls[i:i + 10000]}).encode()
            req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    print(h, len(urls[i:i + 10000]), "URLs:", r.status)
            except urllib.error.HTTPError as e:
                print(h, "HTTP", e.code, e.read()[:200].decode(errors="replace"))
