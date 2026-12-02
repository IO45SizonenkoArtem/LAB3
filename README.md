# Lab3: PostgreSQL, ORM, міграції, валідація, валюти

Навчальний вебзастосунок на Flask для обліку витрат: персистентне сховище
PostgreSQL, ORM (SQLAlchemy), міграції схеми (Alembic), валідація вхідних даних
(Marshmallow), контейнеризація та CI на GitHub Actions. Індивідуальне завдання:

**Студент: Сизоненко Артем Олександрович**

**Група: ІО-45**

**Тема: Інтеграція PostgreSQL, ORM, міграцій, валідації та варіанти бізнес-логіки**

**Мета: Трансформувати In-Memory застосунок у персистентний бекенд із реляційною базою даних PostgreSQL, впровадити ORM, версіонування схем, валідацію даних та розширити бізнес-логіку згідно індивідуального завдання.**

**Варіант 1 - Валюти (Currency)**.

![CI](https://github.com/IO45SizonenkoArtem/Lab3/actions/workflows/ci.yml/badge.svg)

## Стек

- Python 3.11, Flask, gunicorn
- PostgreSQL 16, Flask-SQLAlchemy (ORM), Flask-Migrate / Alembic (міграції)
- Marshmallow (валідація та DTO)
- Docker, Docker Compose
- GitHub Actions, ruff (лінтер)
- Bruno OpenCollection (тестування API)

## Розрахунок варіанта

Формула: `V = (N % 3) + 1`, де `N` - номер залікової книжки.

- `N = 4515`
- `4515 % 3 = 0` (4515 = 3 * 1505, остача 0)
- `V = 0 + 1 = 1`

Варіант 1: **Валюти (Currency)**.

## Індивідуальне завдання (варіант 1)

Вимоги: створити сутність `Currency(id, code, rate)`; додати користувачу
`default_currency_id`; при створенні витрати користувач може передати код
валюти, а якщо валюту не вказано - застосовується валюта користувача за
замовчуванням.

Як це реалізовано:

- Таблиця `currencies` (`id`, `code` - унікальний 3-літерний код, `rate` -
  вартість 1 одиниці валюти в базовій валюті UAH). Міграція `0002` додає
  початкові валюти: UAH (`rate = 1`), USD, EUR.
- У `users` є обов'язкове поле `default_currency_id` (FK на `currencies`).
  Якщо його не передати при створенні користувача, береться базова валюта UAH.
- `POST /record` приймає необов'язкове поле `currency` (код, регістр не
  важливий). Без нього застосовується `default_currency` користувача. Невідомий
  код дає `404`. У запису зберігається `currency_id`, у відповіді повертається
  код валюти.
- Валюту, яку використовують користувачі або записи, видалити не можна: `409`
  (FK з `ON DELETE RESTRICT`).

## Вимоги

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (або Docker Engine + плагін Compose)
- Git
- [Bruno](https://www.usebruno.com/downloads) (для колекції запитів)

Python локально встановлювати не потрібно: усе запускається в контейнерах.

## Запуск через Docker Compose

1. Склонуйте репозиторій:

   ```bash
   git clone https://github.com/IO45SizonenkoArtem/Lab3.git
   cd Lab3
   ```

2. (Необов'язково) задайте параметри БД:

   ```bash
   cp .env.example .env
   ```

   Без `.env` використовуються значення за замовчуванням з `docker-compose.yaml`.

3. Зберіть і запустіть сервіси:

   ```bash
   docker compose up --build
   ```

4. Застосунок буде доступний на `http://localhost:8080`.

Контейнер застосунку стартує лише після того, як PostgreSQL пройде healthcheck,
і одразу застосовує міграції (`flask db upgrade`). Дані зберігаються у
Docker volume `pgdata` і переживають перезапуск контейнерів.

Якщо порт 8080 зайнятий, задайте інший через `HOST_PORT`:

```bash
# Linux / macOS
HOST_PORT=8081 docker compose up --build

# Windows PowerShell
$env:HOST_PORT = "8081"
docker compose up --build
```

Запуск у фоні: `docker compose up --build -d`.
Зупинка: `docker compose down`. Зупинка з видаленням даних БД: `docker compose down -v`.

### Змінні середовища

| Змінна              | За замовчуванням | Опис                          |
|---------------------|------------------|-------------------------------|
| `POSTGRES_DB`       | `expense_db`     | Назва бази даних              |
| `POSTGRES_USER`     | `expense_user`   | Користувач БД                 |
| `POSTGRES_PASSWORD` | `expense_pass`   | Пароль користувача БД         |
| `HOST_PORT`         | `8080`           | Порт застосунку на хості      |

Застосунок підключається до БД за `DATABASE_URL`
(у Compose збирається з `POSTGRES_*`).

## Міграції

Схема БД версіонується через Alembic (Flask-Migrate). Файли міграцій лежать у
`migrations/versions/`:

| Ревізія | Опис                                              |
|---------|---------------------------------------------------|
| `0001`  | Створення таблиць `currencies`, `users`, `categories`, `records` |
| `0002`  | Початкові валюти UAH, USD, EUR                    |

У Docker вони застосовуються автоматично при старті застосунку. Робота з
міграціями вручну (потрібен запущений PostgreSQL і `DATABASE_URL` або
`POSTGRES_*`):

```bash
flask --app app.views db upgrade                           # застосувати міграції
flask --app app.views db downgrade base                    # відкотити все
flask --app app.views db migrate -m "опис" --rev-id 0003   # згенерувати нову міграцію
```

## Ендпоінти

| Метод    | Шлях                              | Опис                       | Успіх | Помилки       |
|----------|-----------------------------------|----------------------------|-------|---------------|
| `GET`    | `/healthz/live`                   | Liveness                   | 200   |               |
| `GET`    | `/healthz/ready`                  | Readiness (перевіряє БД)   | 200   | 503           |
| `GET`    | `/currency`                       | Список валют               | 200   |               |
| `GET`    | `/currency/<currency_id>`         | Валюта за ID               | 200   | 404           |
| `POST`   | `/currency`                       | Створити валюту            | 201   | 400, 409      |
| `DELETE` | `/currency/<currency_id>`         | Видалити валюту            | 204   | 404, 409      |
| `GET`    | `/users`                          | Список користувачів        | 200   |               |
| `GET`    | `/user/<user_id>`                 | Користувач за ID           | 200   | 404           |
| `POST`   | `/user`                           | Створити користувача       | 201   | 400, 404      |
| `DELETE` | `/user/<user_id>`                 | Видалити користувача       | 204   | 404           |
| `GET`    | `/category`                       | Список категорій           | 200   |               |
| `POST`   | `/category`                       | Створити категорію         | 201   | 400           |
| `DELETE` | `/category/<category_id>`         | Видалити категорію         | 204   | 404           |
| `POST`   | `/record`                         | Створити запис про витрату | 201   | 400, 404      |
| `GET`    | `/record/<record_id>`             | Запис за ID                | 200   | 404           |
| `DELETE` | `/record/<record_id>`             | Видалити запис             | 204   | 404           |
| `GET`    | `/record?user_id=X&category_id=Y` | Фільтрація записів         | 200   | 400           |

Видалення користувача або категорії каскадно видаляє їхні записи
(`ON DELETE CASCADE`).

### `POST /currency`

```json
{ "code": "PLN", "rate": 10.5 }
```

`code` - 3 латинські літери (зберігається у верхньому регістрі), `rate` > 0,
не більше 6 знаків після коми. Дублікат коду дає `409`.

### `POST /user`

```json
{ "name": "Taras", "default_currency_id": 2 }
```

`default_currency_id` необов'язковий (за замовчуванням UAH). Неіснуюча валюта дає `404`.

### `POST /record`

```json
{
  "user_id": 1,
  "category_id": 1,
  "amount": 149.99,
  "currency": "EUR"
}
```

`user_id`, `category_id`, `amount` обов'язкові; `amount` від 0.01, не більше
2 знаків після коми. `currency` і `created_at` (ISO-8601) необов'язкові:
без `currency` береться валюта користувача, без `created_at` - поточний час UTC.

Відповідь `201`:

```json
{
  "id": 1,
  "user_id": 1,
  "category_id": 1,
  "currency": "EUR",
  "created_at": "2026-12-02T12:16:59.036144+00:00",
  "amount": 149.99
}
```

### `GET /record?user_id=X&category_id=Y`

Потрібен принаймні один параметр. Без жодного - `400`:

```json
{
  "error": "invalid_request",
  "message": "At least one query parameter ('user_id' or 'category_id') is required for filtration"
}
```

## Валідація

Вхідні JSON-дані та query-параметри перевіряються Marshmallow-схемами
(`app/schemas.py`): типи (рядок замість числа, `true` замість суми
відхиляються), діапазони, довжини, формат коду валюти, невідомі поля.
Відповіді формуються через окремі вихідні схеми (DTO). Помилка валідації -
`400 Bad Request`:

```json
{
  "error": "validation_error",
  "message": "Request validation failed",
  "details": { "amount": ["At most 2 decimal places are allowed."] }
}
```

Інші помилки мають той самий формат `{"error", "message"}`
(`not_found`, `conflict`, `method_not_allowed`, `internal_error`).

## Bruno-колекція

Колекція лежить у `bruno_collection/` (формат OpenCollection, YAML).

1. У Bruno виберіть **Open Collection** і вкажіть папку `bruno_collection/`.
2. Оберіть оточення `local` (`baseUrl = http://localhost:8080`).
3. Запустіть застосунок і натисніть **Run** на колекції.

Папки: `currency`, `users`, `category`, `record` (по порядку виконання).
Запити зберігають `id` у змінні, тому наступні працюють без ручного
копіювання, а колекцію можна запускати повторно: дані в БД зберігаються між
запусками, тому код нової валюти генерується випадково. Для віддаленого
сервера змініть `baseUrl` в `environments/production.yml`.

## Локальна розробка (без Docker для застосунку)

Потрібен запущений PostgreSQL (наприклад, локальна інсталяція) і змінна
`DATABASE_URL`.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg2://expense_user:expense_pass@localhost:5432/expense_db
flask --app app.views db upgrade
python -m app.views              # порт задається змінною PORT (за замовчуванням 8080)
ruff check .                     # лінтер
```

## Структура проєкту

```
.
├── .github/workflows/ci.yml   # CI: лінтер, compose config, запуск стеку, smoke-тест
├── app/
│   ├── __init__.py
│   ├── config.py              # підключення до БД
│   ├── models.py              # ORM-моделі (Currency, User, Category, Record)
│   ├── schemas.py             # валідація входу та DTO відповідей
│   └── views.py               # ендпоінти, обробка помилок, healthcheck
├── bruno_collection/          # Bruno OpenCollection
├── migrations/
│   └── versions/              # 0001_create_tables, 0002_seed_currencies
├── Dockerfile
├── docker-compose.yaml        # app + PostgreSQL 16
├── .env.example
├── requirements.txt           # залежності застосунку
├── requirements-dev.txt       # інструменти розробки (ruff)
├── ruff.toml
└── README.md
```

## CI

При кожному `push` і `pull_request` у `main`/`master` GitHub Actions:

1. встановлює залежності розробки та запускає `ruff check .`;
2. перевіряє конфігурацію `docker compose config`;
3. збирає образ і піднімає стек (`docker compose up -d --build --wait`):
   запускаються PostgreSQL, застосовуються міграції, застосунок проходить healthcheck;
4. робить smoke-запит `GET /healthz/ready`;
5. зупиняє стек і видаляє volume.
