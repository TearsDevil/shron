# Схрон — Slavic Survival Idle RPG (Telegram Mini App)

Релиз **v0.0.1** — базовый монорепозиторий проекта:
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
Путь обучения в этой версии использует состояние клиента.
