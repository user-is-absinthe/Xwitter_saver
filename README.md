# Xwitter Saver Bot

MVP Telegram-бот на Python 3.14, который принимает ссылку на публичный пост X/Twitter, достает текст и медиа без официального X API, кэширует результат в приватном Telegram-канале и затем раздает его пользователям через `copyMessage` / `copyMessages`.

## Что умеет

- принимает ссылки `x.com/.../status/...` и `twitter.com/.../status/...`
- нормализует URL и извлекает `post_id`
- версионирует Telegram-пользователей в SQLite
- хранит кэш сообщений в приватном Telegram-канале
- повторные запросы отдает из кеша без повторной загрузки медиа
- основной extractor работает через публичный HTML, fallback можно включить через `yt-dlp`

## Стек

- Python 3.14
- aiogram 3.x
- SQLAlchemy 2.x async
- SQLite + aiosqlite
- Alembic
- httpx
- tenacity
- BeautifulSoup4 + lxml
- pytest

## Быстрый запуск

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e ".[dev]"
cp app/config.example.py app/config.py
alembic upgrade head
python -m app.main
```

## Что заполнить в `app/config.py`

Откройте `app/config.py` и задайте:

- `BOT_TOKEN` — токен вашего Telegram-бота
- `CACHE_CHAT_ID` — id приватного канала для кеша
- `DATABASE_URL` — обычно `sqlite+aiosqlite:///./bot.db`
- `FEATURE_YTDLP_FALLBACK` — `True`, если хотите fallback через `yt-dlp`

`app/config.py` уже добавлен в `.gitignore`. Этот файл нельзя коммитить в GitHub.

## Как создать бота и cache channel

1. Создайте бота через [@BotFather](https://t.me/BotFather).
2. Создайте приватный Telegram-канал.
3. Добавьте бота в канал администратором.
4. Узнайте `CACHE_CHAT_ID`.

Простой способ узнать `CACHE_CHAT_ID`:

- временно перешлите любое сообщение из канала боту, либо воспользуйтесь любым удобным способом просмотра `chat_id`
- для приватного канала id обычно выглядит как `-100...`

## SQLite и миграции

SQLite-файл создастся автоматически после запуска миграции:

```bash
alembic upgrade head
```

Если нужно откатить:

```bash
alembic downgrade -1
```

## yt-dlp fallback

Если HTML extractor не смог достать пост, бот может попробовать `yt-dlp`.

Нужно:

```bash
pip install yt-dlp
```

И в `app/config.py`:

```python
FEATURE_YTDLP_FALLBACK = True
```

## Ограничения

- это неофициальный парсинг публичной страницы X/Twitter, поэтому верстка сайта может меняться
- приватные, удаленные, age-restricted и geo-restricted посты могут не извлекаться
- большие медиа могут упираться в лимиты Telegram
- проект рассчитан на один процесс и небольшую нагрузку

## Структура

```text
app/
  bot/
  db/
  handlers/
  models/
  repositories/
  services/
    cache/
    requests/
    startup/
    telegram/
    users/
    xextract/
  utils/
alembic/
tests/
```
