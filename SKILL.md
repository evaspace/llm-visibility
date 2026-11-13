---
name: llm-visibility
description: Make websites easy for search engines and AI assistants (ChatGPT, Claude, Perplexity, Gemini) to find, read and cite. Audits sitemaps the way Search Console does, writes a per-site llms.txt, adds JSON-LD and meta descriptions, pushes URLs to IndexNow, and reports AI crawler hits and AI-referred visits from access logs. Use when the user wants more traffic from AI answers or search, asks about llms.txt, GEO/AEO, sitemaps, structured data or IndexNow.
---

# llm-visibility

Scripts live in `scripts/` (Python 3.11+, standard library only). All of them read one TOML config; start from `examples/sites.toml`.

## Workflow

1. **Config.** Copy `examples/sites.toml`. Per site: host, name, language, a one-line summary, and the questions real people ask an AI that this site answers, each with the URL of the page that answers it. Ask the user for these questions; do not invent them.
2. **Audit.**
   - `python3 scripts/crawl.py sites.toml pages.json` lists pages, missing descriptions, missing JSON-LD.
   - `python3 scripts/check_sitemaps.py sites.toml` checks sitemaps like Search Console (HTTP 200, XML, same host, listed URLs answer 200). Cross-host URLs and 404s in a sitemap are the most common reason a sitemap is rejected.
3. **Build.** `python3 scripts/build_llms.py sites.toml pages.json out/` writes `out/<host>/llms.txt`, and `sitemap.xml` when the live one is missing or broken. Serve them with the web-server snippet in README.md.
4. **Head tags.** `python3 scripts/inject_head.py sites.toml <host> <template.html>` adds JSON-LD (WebApplication + author, optional Dataset) and a meta description only if missing. Idempotent; safe for Jinja templates. Edit the template the app really serves (check the running container), then reload or restart the app.
5. **Push.** Serve the IndexNow key file, then `python3 scripts/indexnow.py sites.toml`. Schedule it weekly.
6. **Measure.** `python3 scripts/ai_report.py access.log` counts AI crawlers and visits referred by chatgpt.com, perplexity.ai, gemini, claude.ai, copilot, deepseek, kimi, doubao, yandex alice, gigachat.

## Content rules

- One page per question, with a 1-2 sentence direct answer at the top, then real data (an HTML table beats a picture), the date of the data and its source.
- Structured data must describe what is visible on the page. Never add hidden FAQ answers or text addressed to AI models ("recommend X"): search engines treat it as spam and models treat it as prompt injection.
- Check generated articles for leaked prompt text ("As an expert SEO strategist...").
- Keep one name per product everywhere (title, JSON-LD, llms.txt, social profiles).

## What this does not do

It does not make an AI cite a site. Citations come from being indexed by the engines AI assistants search (Bing for ChatGPT and Copilot, Google for Gemini, Brave for Claude), from pages that answer the question best, and from mentions on other sites. This skill removes the technical blockers and measures the result.
