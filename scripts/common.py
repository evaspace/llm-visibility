"""Shared helpers: config loading (TOML, stdlib only) and HTTP GET."""
import re
import sys
import tomllib
import urllib.error
import urllib.request

UA = "llm-visibility/1.0 (+https://github.com/evaspace/llm-visibility)"


def load(path):
    """Config from a TOML file, or a bare site address (example.com) for a run without any file."""
    host = re.sub(r"^https?://|/.*$", "", str(path))
    if re.fullmatch(r"[\w-]+(\.[\w-]+)+", host) and not host.endswith(".toml"):
        cfg = {"site": [{"host": host}]}
    else:
        with open(path, "rb") as f:
            cfg = tomllib.load(f)
    cfg.setdefault("site", [])
    for s in cfg["site"]:
        s.setdefault("lang", "en")
        s.setdefault("questions", [])
    return cfg


def get(url, timeout=15, ua=UA):
    """Return (status, content_type, body bytes, final_url). Never raises on HTTP errors."""
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(5_000_000), r.url
    except urllib.error.HTTPError as e:
        return e.code, "", b"", url
    except Exception as e:  # DNS, TLS, timeout
        return 0, str(e), b"", url


def config_arg():
    if len(sys.argv) < 2:
        sys.exit(f"usage: {sys.argv[0]} sites.toml|example.com [...]")
    return load(sys.argv[1])
