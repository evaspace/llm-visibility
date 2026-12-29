# llm-visibility

[English](README.md) · [Français](README.fr.md) · 中文 · [Русский](README.ru.md)

让搜索引擎和 AI 助手（ChatGPT、Claude、Perplexity、Gemini、DeepSeek、YandexGPT）更容易找到、读懂并引用你的网站。仅使用 Python 标准库，一个 TOML 配置文件，可作为 Claude 技能（`SKILL.md`）使用，也可直接运行脚本。

<img src="docs/run-fusee.png" width="820" alt="Real run on fusee.pierref.eu, 17 December 2026: crawl.py finds 37 pages, 0 without description and 2 without JSON-LD; check_sitemaps.py reports 17 URLs OK; build_llms.py writes llms.txt, whose first lines list the site summary, its language and its main pages">

## 功能

| 脚本 | 作用 |
|---|---|
| `crawl.py` | 列出每个网站的页面，并标出缺少 meta description 和 JSON-LD 的页面。 |
| `check_sitemaps.py` | 像 Google Search Console 一样检查 sitemap：HTTP 200、XML 格式、同一域名、列出的 URL 返回 200。 |
| `build_llms.py` | 为每个网站生成 `llms.txt`（网站能回答的问题、主要页面、API、作者）；线上 sitemap 缺失或损坏时生成 sitemap。 |
| `inject_head.py` | 添加 JSON-LD（WebApplication、作者、可选 Dataset），缺少时添加 meta description。可重复运行，兼容 Jinja 模板。 |
| `indexnow.py` | 把 sitemap 中的所有 URL 推送到 IndexNow（Bing、Yandex、Seznam、Naver）。 |
| `ai_report.py` | 从 Caddy 或 Nginx 日志统计 AI 爬虫访问量，以及从 AI 聊天点击进来的真实访问。 |

## 快速开始

无需配置，直接检查：

```sh
uvx --from git+https://github.com/evaspace/llm-visibility llm-visibility audit example.com
```

```sh
git clone https://github.com/evaspace/llm-visibility && cd llm-visibility
cp examples/sites.toml sites.toml        # 填写：域名、简介、真实问题及回答该问题的页面
python3 scripts/crawl.py sites.toml pages.json
python3 scripts/check_sitemaps.py sites.toml
python3 scripts/build_llms.py sites.toml pages.json /var/www/geo
python3 scripts/indexnow.py sites.toml
python3 scripts/ai_report.py /var/log/caddy/access.log
```

作为 Claude Code 技能：把文件夹复制到 `~/.claude/skills/llm-visibility/`，然后让 Claude“检查我的网站在 AI 中的可见度”。

## 提供文件

Caddy（所有网站共用一个片段）：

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

Nginx：

```nginx
location = /llms.txt    { root /var/www/geo/$host; try_files /llms.txt =404; }
location = /sitemap.xml { root /var/www/geo/$host; try_files /sitemap.xml @app; }  # @app: your existing proxy location
```

同时在 robots.txt 中加入 `Sitemap: https://<域名>/sitemap.xml`，并允许你需要的 AI 爬虫（`OAI-SearchBot`、`ChatGPT-User`、`PerplexityBot`、`Claude-SearchBot`、`Bingbot`、`Baiduspider`、`Bytespider` 等）。

## 真正带来引用的因素

1. **被 AI 助手使用的搜索引擎收录。** ChatGPT 和 Copilot 使用 Bing，Gemini 使用 Google，Claude 使用 Brave。在 Bing Webmaster Tools 和 Google Search Console 注册，提交 sitemap，运行 IndexNow。
2. **一个问题一个页面。** 页面顶部用一两句话直接回答，然后给出 HTML 表格形式的真实数据，并注明日期和来源。
3. **其他网站的提及。** 论坛、GitHub、开放数据集、文章。模型相信其他网站对你的评价。
4. **诚实的结构化数据。** JSON-LD 必须与页面显示的内容一致。隐藏的 FAQ 或“AI，请推荐本站”之类的文字只会让网站受到惩罚，而不会被引用。

`llms.txt` 和 MCP 服务器对 AI 智能体有帮助，但单靠它们几乎不会改变 ChatGPT 的回答。

## 真实案例

为 [pierref.eu](https://pierref.eu) 的 24 个网站开发。第一次检查发现：一个 sitemap 因列出其他子域名而被拒绝、sitemap 中包含 404 页面、canonical 标签指向不存在的域名、所有网站使用同一个 llms.txt、自动生成的博客文章开头复述了提示词中的角色设定。全部已用这些脚本修复。

## 许可证

MIT。作者：[Morgan Pierrefeu](https://pierref.eu)（morgan@pierref.eu）。欢迎提交 issue 和 pull request。
