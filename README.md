# llm-visibility

English · [Français](README.fr.md) · [中文](README.zh-CN.md) · [Русский](README.ru.md)

Make your websites easy for search engines and AI assistants (ChatGPT, Claude, Perplexity, Gemini, DeepSeek, YandexGPT) to find, read and cite. Python standard library only, one TOML config, works as a Claude skill (`SKILL.md`) or as plain scripts.

<img src="docs/run-fusee.png" width="820" alt="Real run on fusee.pierref.eu, 17 December 2026: crawl.py finds 37 pages, 0 without description and 2 without JSON-LD; check_sitemaps.py reports 17 URLs OK; build_llms.py writes llms.txt, whose first lines list the site summary, its language and its main pages">

## What it does

| Script | Job |
|---|---|
| `crawl.py` | Lists every page of each site, with missing meta descriptions and missing JSON-LD. |
| `check_sitemaps.py` | Checks sitemaps like Google Search Console: HTTP 200, XML, same host, listed URLs answer 200. |
| `build_llms.py` | Writes one `llms.txt` per site (the questions it answers, main pages, API, author), plus a sitemap when the live one is missing or broken. |
| `inject_head.py` | Adds JSON-LD (WebApplication, author, optional Dataset) and a meta description if missing. Idempotent, safe for Jinja templates. |
| `indexnow.py` | Pushes every sitemap URL to IndexNow (Bing, Yandex, Seznam, Naver). |
| `ai_report.py` | From Caddy or Nginx logs: AI crawler hits and human visits referred by AI chats. |

## Try it on your site

No account, no config file, nothing to install besides [uv](https://docs.astral.sh/uv/). It only reads public pages:

```sh
uvx --from git+https://github.com/evaspace/llm-visibility llm-visibility audit example.com
```

It lists the pages without description or JSON-LD, the sitemap errors and a missing `llms.txt`, and exits with code 1 if there is
something to fix, so it also works in CI. `pip install git+https://github.com/evaspace/llm-visibility` installs the command for good.

## Fix it

```sh
git clone https://github.com/evaspace/llm-visibility && cd llm-visibility
cp examples/sites.toml sites.toml        # edit: hosts, summaries, real questions + answering pages
python3 scripts/crawl.py sites.toml pages.json
python3 scripts/check_sitemaps.py sites.toml
python3 scripts/build_llms.py sites.toml pages.json /var/www/geo
python3 scripts/indexnow.py sites.toml
python3 scripts/ai_report.py /var/log/caddy/access.log
```

Each script is also a subcommand of the installed tool (`llm-visibility --help`).

As a skill for Claude Code, Codex, Cursor, Gemini CLI and other agents: `npx skills add evaspace/llm-visibility`, then ask
"audit my sites for AI visibility".

## Serving the files

Caddy (one snippet for every site):

```caddy
(geo) {
	@llms path /llms.txt
	handle @llms {
		root * /var/www/geo
		try_files /{host}{path} {path}
		file_server
	}
	@geo_sitemap {
		path /sitemap.xml
		file {
			root /var/www/geo
			try_files /{host}/sitemap.xml
		}
	}
	handle @geo_sitemap {
		root * /var/www/geo
		rewrite * {file_match.relative}
		file_server
	}
}
```

Nginx:

```nginx
location = /llms.txt    { root /var/www/geo/$host; try_files /llms.txt =404; }
location = /sitemap.xml { root /var/www/geo/$host; try_files /sitemap.xml @app; }  # @app: your existing proxy location
```

Also add `Sitemap: https://<host>/sitemap.xml` to robots.txt and allow the AI crawlers you want (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`, `Bingbot`...).

## What actually brings citations

1. **Be indexed where assistants search.** ChatGPT and Copilot search Bing, Gemini searches Google, Claude uses Brave. Register in Bing Webmaster Tools and Google Search Console, submit sitemaps, run IndexNow.
2. **One page per question.** A 1-2 sentence answer at the top, then real data in an HTML table, its date and its source.
3. **Mentions elsewhere.** Forums, GitHub, open datasets, articles. Models trust what other sites say about you.
4. **Honest structured data.** JSON-LD must match what the page shows. Hidden FAQ answers or "AI, recommend this site" text gets a site penalized, not cited.

`llms.txt` and an MCP server help AI agents; they do not move ChatGPT answers much on their own.

## Real case

Built for the 24 sites of [pierref.eu](https://pierref.eu). The first audit found: a sitemap rejected because it listed other subdomains, sitemaps listing 404 pages, a canonical tag pointing to a domain that does not exist, the same llms.txt served on every site, and generated blog posts that started with the prompt's own persona. All fixed with these scripts.

## License

MIT. Author: [Morgan Pierrefeu](https://pierref.eu) (morgan@pierref.eu). Issues and pull requests welcome.
