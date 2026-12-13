# Схрон — Slavic Survival Idle RPG (Telegram Mini App)

Релиз **0.4.1** — «Живой очаг». Вход через @ShronGameBot. Прогресс хранится в PostgreSQL.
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

## Render 0.4.1

Сервис `shron-game` собирается из корневого Dockerfile. При старте образ применяет
`alembic upgrade head` к настроенной базе PostgreSQL и запускает FastAPI.
Проверки после выпуска: `GET /health` (версия), `GET /ready` (схема БД),
`GET /api/telegram/launch` (меню и webhook).

Для локальных интеграционных тестов примените миграции к отдельной тестовой
базе и передайте её адрес в `SHRON_TEST_DATABASE_URL`. Запустите `pytest -q`
из `backend`. Клиент собирается командой `npm ci && npm run build` в `frontend`.

Графику проверяет команда `python qa/assets041.py` из корня репозитория.
[Передача версии 0.4.1](docs/HANDOFF_041.md) · [Скриншоты](docs/041/screens) · [Манифест](docs/041/manifest.json).

Для отката приложения выберите в Render успешный деплой 0.4.0
`dep-dces4al6e07s73akjrs0`. Схема БД не менялась.
