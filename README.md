# ОбувьСервис: proposal, demos and a working "price by photo" bot

A commercial proposal with live demos, made for the ОбувьСервис shoe repair and tailoring workshop in Minsk (4 Berestyanskaya St). The demos are concepts. They were made without the business's involvement; prices, terms and working hours are placeholders.

Live: https://guzerchuk.site/demo/obuvservice/

| Path | What it is |
| --- | --- |
| `public/index.html` | Commercial proposal (КП): what we see, the offer, embedded demos, price, timeline |
| `public/bot/` | Web emulator of the Telegram bot: shoe type, problem, instant price range, sample photos, comment, contact; master card with "exact price / see in person / accepted", order statuses, "ready" notice, review request. "Сценарий" plays the whole flow |
| `public/site/` | One-page site: hero, price list with search and category filter, before/after sliders, ratings, Yandex map, contacts |
| `public/insta/` | Instagram Direct automation emulator (generic `index.html`, ОбувьСервис data in `brand.js`) |
| `public/data/prices.json` | Single price list (about 25 items, BYN ranges and terms, all approximate) used by the site, the bot emulator and the bot (`bot/prices.json` is a copy, a test checks they match) |
| `public/tokens.css` | Shared design tokens (dark leather, cognac accent, Bitter + Manrope) |
| `public/img/` | Stock photos from Wikimedia Commons and drawn SVG illustrations; see `img/CREDITS.txt` |
| `bot/` | The real Telegram bot: Python 3.11 + aiogram 3 + SQLite, pytest suite, Docker. See `bot/README.md` (Russian) |
| `SHOWCASE.md` | 2-minute demo script and questions for the owner (Russian) |

The web pages are static HTML/CSS/JS with no build step:

```bash
cd public && python3 -m http.server 8080
```

Deploy the pages with `./deploy.sh`. The bot is not deployed: it needs a token from @BotFather (see `bot/README.md`).

Author: Dmitry Guzerchuk, [guzerchuk.site](https://guzerchuk.site), [@guzerchuk](https://t.me/guzerchuk)
