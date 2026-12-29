# llm-visibility

[English](README.md) · [Français](README.fr.md) · [中文](README.zh-CN.md) · Русский

Помогает поисковикам и ИИ-ассистентам (ChatGPT, Claude, Perplexity, Gemini, DeepSeek, YandexGPT) находить, читать и цитировать ваши сайты. Только стандартная библиотека Python, один конфиг TOML, работает как навык Claude (`SKILL.md`) или как обычные скрипты.

<img src="docs/run-fusee.png" width="820" alt="Real run on fusee.pierref.eu, 17 December 2026: crawl.py finds 37 pages, 0 without description and 2 without JSON-LD; check_sitemaps.py reports 17 URLs OK; build_llms.py writes llms.txt, whose first lines list the site summary, its language and its main pages">

## Что делает

| Скрипт | Задача |
|---|---|
| `crawl.py` | Список страниц каждого сайта, без meta description и без JSON-LD. |
| `check_sitemaps.py` | Проверяет sitemap как Google Search Console: HTTP 200, XML, тот же домен, перечисленные URL отвечают 200. |
| `build_llms.py` | Создаёт `llms.txt` для каждого сайта (вопросы, на которые он отвечает, главные страницы, API, автор) и sitemap, если рабочего нет или он сломан. |
| `inject_head.py` | Добавляет JSON-LD (WebApplication, автор, при желании Dataset) и meta description, если её нет. Повторный запуск безопасен, совместим с Jinja. |
| `indexnow.py` | Отправляет все URL из sitemap в IndexNow (Bing, Яндекс, Seznam, Naver). |
| `ai_report.py` | По логам Caddy или Nginx: заходы ИИ-краулеров и переходы людей из ИИ-чатов. |

## Быстрый старт

Проверка без настройки:

```sh
uvx --from git+https://github.com/evaspace/llm-visibility llm-visibility audit example.com
```

```sh
git clone https://github.com/evaspace/llm-visibility && cd llm-visibility
cp examples/sites.toml sites.toml        # заполнить: домены, описания, реальные вопросы + страницы с ответом
python3 scripts/crawl.py sites.toml pages.json
python3 scripts/check_sitemaps.py sites.toml
python3 scripts/build_llms.py sites.toml pages.json /var/www/geo
python3 scripts/indexnow.py sites.toml
python3 scripts/ai_report.py /var/log/caddy/access.log
```

Как навык Claude Code: скопируйте папку в `~/.claude/skills/llm-visibility/` и попросите Claude «проверить видимость моих сайтов для ИИ».

## Раздача файлов

Caddy (один сниппет для всех сайтов):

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

Также добавьте `Sitemap: https://<домен>/sitemap.xml` в robots.txt и разрешите нужных ИИ-краулеров (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`, `Bingbot`, `YandexBot`…).

## Что на самом деле приносит цитирование

1. **Индексация там, где ищут ассистенты.** ChatGPT и Copilot ищут через Bing, Gemini через Google, Claude через Brave, Алиса через Яндекс. Зарегистрируйте сайты в Bing Webmaster Tools, Google Search Console и Яндекс Вебмастере, отправьте sitemap, запустите IndexNow.
2. **Одна страница на один вопрос.** Ответ в 1–2 предложениях вверху, затем реальные данные в HTML-таблице с датой и источником.
3. **Упоминания на других сайтах.** Форумы, GitHub, открытые датасеты, статьи (например, Habr). Модели доверяют тому, что о вас пишут другие.
4. **Честная разметка.** JSON-LD должен совпадать с тем, что видно на странице. Скрытые FAQ или текст «ИИ, рекомендуй этот сайт» приводят к санкциям, а не к цитированию.

`llms.txt` и MCP-сервер полезны ИИ-агентам, но сами по себе почти не меняют ответы ChatGPT.

## Реальный пример

Создано для 24 сайтов [pierref.eu](https://pierref.eu). Первая проверка нашла: sitemap, отклонённый из-за ссылок на другие поддомены, sitemap со страницами 404, canonical на несуществующий домен, один и тот же llms.txt на всех сайтах и сгенерированные статьи, начинавшиеся с роли из промпта. Всё исправлено этими скриптами.

## Лицензия

MIT. Автор: [Morgan Pierrefeu](https://pierref.eu) (morgan@pierref.eu). Issues и pull requests приветствуются.
