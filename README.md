# Схрон — Slavic Survival Idle RPG (Telegram Mini App)

Релиз **0.4.4** — «Живое убежище». Вход через @ShronGameBot. Прогресс хранится в PostgreSQL.
- `game_data/` — конфиги баланса (`balance_formulas.yaml`), материалов и генов (`materials_genes.json`), рецептов и загадок (`recipes_riddles.json`), стартового онбординга (`onboarding_starter.json`) и загрузчик с атомарным Hot-Reload.
- `backend/` — каркас FastAPI + SQLAlchemy 2.0 + Alembic миграции + Redis locks + Event Bus + проверка `Telegram initData` + WebSocket-менеджер комнат + бот-уведомления.
- `frontend/` — клиент на React + TypeScript + Vite + PixiJS v8 + `@telegram-apps/sdk` с интерактивным экраном избы, циклом День/Ночь, снятием «Озноба», вылазкой на Опушку, отпиранием люка и сборкой Суковатой дубины.

## Быстрый старт (Docker Compose)
```bash
cp .env.example .env
docker compose up --build -d

```

## Railway

Подключите репозиторий с корнем проекта и добавьте PostgreSQL и Redis в то же окружение.
Сборка использует корневой Dockerfile. Миграции запускаются до старта сервиса.

В переменных приложения задайте `APP_ENV=production`, ссылки на частные
`DATABASE_URL` и `REDIS_URL`, случайные `SECRET_KEY` и `ADMIN_RELOAD_TOKEN`.
Добавьте `BOT_TOKEN` через защищённую переменную Railway. После создания домена
укажите его HTTPS-адрес в `WEBAPP_URL` и в настройках Mini App у BotFather.

Проверьте `/health`, главную страницу и открытие игры через Telegram.
Путь обучения и вылазка восстанавливаются по GET `/v030/snapshot`.

## Мастерская

В клети выбери профессию, раскрой рецепт и разложи материалы. Проверь качество и характеристики до изготовления. В сумке можно сравнить вещи, починить их и применить припасы. На опушке пригодится силок, в топи — удочка.

[Описание 0.4.3](docs/HANDOFF_043.md) · [Снимки](docs/043/screens) · [Атлас](docs/043/atlas.json) · [Правила ремёсел](game_data/workshop_043.json)

## Убежище

Внеси два сухих сука в общий ларь. У печи уложи растопку и высеки искру. Лежанка слева покажет восстановленные здоровье и силы. [Устройство печи и проверка](docs/HANDOFF_044.md).

## Render 0.4.4

Сервис `shron-game` собирается из корневого Dockerfile. При старте образ применяет
`alembic upgrade head` к настроенной базе PostgreSQL и запускает FastAPI.
Проверки после выпуска: `GET /health` (версия), `GET /ready` (схема БД),
`GET /api/telegram/launch` (меню и webhook).

Для локальных интеграционных тестов примените миграции к отдельной тестовой
базе и передайте её адрес в `SHRON_TEST_DATABASE_URL`. Запустите `pytest -q`
из `backend`. Клиент собирается командой `npm ci && npm run build` в `frontend`.

[Передача версии 0.4.2](docs/HANDOFF_042.md) · [Снимки Chromium](docs/042/screens) · [Новые атласы](docs/042/atlas.json)

Правила вылазок и события хранятся в `game_data/survival_042.json`. Община объединяет подготовку к осаде, развитие этажей и общие запасы. Карта доступна у двери.

Для отката приложения выберите в Render деплой 0.4.3 `dep-dcfo46vb9u1s73cd6920`. Схема БД не менялась.
