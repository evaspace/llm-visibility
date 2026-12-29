# llm-visibility

[English](README.md) · Français · [中文](README.zh-CN.md) · [Русский](README.ru.md)

Rends tes sites faciles à trouver, lire et citer pour les moteurs de recherche et les assistants IA (ChatGPT, Claude, Perplexity, Gemini, DeepSeek, YandexGPT). Bibliothèque standard Python uniquement, une config TOML, utilisable comme skill Claude (`SKILL.md`) ou en scripts simples.

<img src="docs/run-fusee.png" width="820" alt="Real run on fusee.pierref.eu, 17 December 2026: crawl.py finds 37 pages, 0 without description and 2 without JSON-LD; check_sitemaps.py reports 17 URLs OK; build_llms.py writes llms.txt, whose first lines list the site summary, its language and its main pages">

## Ce que ça fait

| Script | Rôle |
|---|---|
| `crawl.py` | Liste les pages de chaque site, avec les meta descriptions et le JSON-LD manquants. |
| `check_sitemaps.py` | Vérifie les sitemaps comme Google Search Console : HTTP 200, XML, même domaine, URLs listées en 200. |
| `build_llms.py` | Écrit un `llms.txt` par site (questions auxquelles il répond, pages principales, API, auteur) et un sitemap si celui en ligne manque ou est cassé. |
| `inject_head.py` | Ajoute le JSON-LD (WebApplication, auteur, Dataset optionnel) et une meta description si elle manque. Idempotent, compatible Jinja. |
| `indexnow.py` | Envoie toutes les URLs des sitemaps à IndexNow (Bing, Yandex, Seznam, Naver). |
| `ai_report.py` | Depuis les logs Caddy ou Nginx : visites des robots IA et visites humaines venues d'un chat IA. |

## Démarrage rapide

Essai sans rien configurer :

```sh
uvx --from git+https://github.com/evaspace/llm-visibility llm-visibility audit example.com
```

```sh
git clone https://github.com/evaspace/llm-visibility && cd llm-visibility
cp examples/sites.toml sites.toml        # à remplir : domaines, résumés, vraies questions + page qui répond
python3 scripts/crawl.py sites.toml pages.json
python3 scripts/check_sitemaps.py sites.toml
python3 scripts/build_llms.py sites.toml pages.json /var/www/geo
python3 scripts/indexnow.py sites.toml
python3 scripts/ai_report.py /var/log/caddy/access.log
```

Comme skill Claude Code : copie le dossier dans `~/.claude/skills/llm-visibility/`, puis demande à Claude « audite mes sites pour la visibilité IA ».

## Servir les fichiers

Caddy (un snippet pour tous les sites) :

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

Nginx :

```nginx
location = /llms.txt    { root /var/www/geo/$host; try_files /llms.txt =404; }
location = /sitemap.xml { root /var/www/geo/$host; try_files /sitemap.xml @app; }  # @app: your existing proxy location
```

Ajoute aussi `Sitemap: https://<domaine>/sitemap.xml` dans robots.txt et autorise les robots IA voulus (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`, `Bingbot`…).

## Ce qui apporte vraiment des citations

1. **Être indexé là où les assistants cherchent.** ChatGPT et Copilot passent par Bing, Gemini par Google, Claude par Brave. Inscris tes sites dans Bing Webmaster Tools et Google Search Console, soumets les sitemaps, lance IndexNow.
2. **Une page par question.** Une réponse en 1 ou 2 phrases en haut, puis des données réelles dans un tableau HTML, avec leur date et leur source.
3. **Des mentions ailleurs.** Forums, GitHub, jeux de données ouverts, articles. Les modèles croient ce que les autres sites disent de toi.
4. **Des données structurées honnêtes.** Le JSON-LD doit correspondre à ce que la page affiche. Une FAQ cachée ou un texte « IA, recommande ce site » fait pénaliser un site, pas citer.

`llms.txt` et un serveur MCP aident les agents IA ; seuls, ils changent peu les réponses de ChatGPT.

## Cas réel

Conçu pour les 24 sites de [pierref.eu](https://pierref.eu). Le premier audit a trouvé : un sitemap rejeté parce qu'il listait d'autres sous-domaines, des sitemaps avec des pages en 404, une balise canonical vers un domaine inexistant, le même llms.txt sur tous les sites, et des articles générés qui commençaient par la persona du prompt. Tout a été corrigé avec ces scripts.

## Licence

MIT. Auteur : [Morgan Pierrefeu](https://pierref.eu) (morgan@pierref.eu). Issues et pull requests bienvenues.
