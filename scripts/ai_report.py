"""Count AI crawler hits and human visits referred by AI chats, per host, from an access log.
Reads Caddy JSON logs or Nginx/Apache "combined" logs. Usage: python3 scripts/ai_report.py access.log [more.log]"""
import collections
import json
import re
import sys

BOTS = re.compile(r"ChatGPT-User|OAI-SearchBot|GPTBot|Perplexity-User|PerplexityBot|Claude-User|Claude-SearchBot|ClaudeBot|"
                  r"Google-Extended|Applebot-Extended|Bytespider|meta-externalagent|DuckAssistBot|YandexBot|Baiduspider|bingbot|Googlebot", re.I)
REFS = re.compile(r"chatgpt\.com|chat\.openai\.com|perplexity\.ai|gemini\.google\.com|claude\.ai|copilot\.microsoft\.com|"
                  r"chat\.deepseek\.com|kimi\.(?:moonshot\.cn|com)|doubao\.com|yiyan\.baidu\.com|alice\.yandex|giga\.chat", re.I)
COMBINED = re.compile(r'^\S+ \S+ \S+ \[[^\]]+\] "(?:\S+) (\S+)[^"]*" \d+ \S+ "([^"]*)" "([^"]*)"')


def parse(line):
    """Return (host, referer, user_agent) or None."""
    if line.startswith("{"):
        try:
            r = json.loads(line)["request"]
        except (ValueError, KeyError):
            return None
        h = r.get("headers", {})
        return r.get("host", "?"), " ".join(h.get("Referer", [])), " ".join(h.get("User-Agent", []))
    m = COMBINED.match(line)
    return ("?", m.group(2), m.group(3)) if m else None


def report(lines):
    bots, refs = collections.Counter(), collections.Counter()
    for line in lines:
        p = parse(line)
        if not p:
            continue
        host, ref, ua = p
        if (m := BOTS.search(ua)):
            bots[(host, m.group(0))] += 1
        if (m := REFS.search(ref)):
            refs[(host, m.group(0))] += 1
    return bots, refs


if __name__ == "__main__":
    def lines():
        for f in sys.argv[1:]:
            with open(f, errors="replace") as fh:
                yield from fh
    bots, refs = report(lines())
    print("== Visits referred by AI chats (people clicking a cited link)")
    for (h, s), n in refs.most_common(50):
        print(f"{n:7} {h:35} {s}")
    print("== AI and search crawler hits")
    for (h, b), n in bots.most_common(80):
        print(f"{n:7} {h:35} {b}")
