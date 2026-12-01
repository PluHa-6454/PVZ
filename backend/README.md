# Backend системы мониторинга и анализа почасовой загрузки ПВЗ

Реализация серверной части по ТЗ `ТЗ_ПВЗ_v1.0.pdf` и сценариям UC1–UC7 из `c4ucd`.

Стек: **Python 3.13 · FastAPI · SQLAlchemy 2.0 · PostgreSQL · Alembic · JWT**. Для локальной разработки и тестов поддерживается SQLite.

## Что реализовано

Модель данных включает 7 предметных таблиц ТЗ (`pvz`, `schedule`, `operations`, `problem_rows`, `tariffs`, `costs`, `audit_log`) и служебную таблицу `users` для JWT-аутентификации.

| UC | Сценарий | Основные эндпойнты |
|---|---|---|
| UC1 | Регистрация операции ПВЗ | `POST /api/v1/operations`, `GET /api/v1/problem-rows` |
| UC2 | Отчёт «Загрузка ПВЗ» | `GET /api/v1/reports/load`, `/reports/load/heatmap` |
| UC3 | Анализ загрузки по региону | `GET /api/v1/reports/region/summary` |
| UC4 | Экспорт отчёта в CSV | `GET /api/v1/reports/load/export` |
| UC5 | API-карта зон и анализ пересечений | `GET /api/v1/pvz/zones`, `POST /api/v1/pvz/zones/analyze`, `GET /api/v1/pvz/zones/export` |
| UC6 | Финансовая эффективность ПВЗ | `GET /api/v1/finance/efficiency` |
| UC7 | Тарифы и статьи затрат | `/api/v1/pvz/{id}/tariffs`, `/api/v1/costs`, `/api/v1/audit-log` |

Дополнительно: KPI (5 метрик), сравнение T1/T2, JWT и 6 ролей, аудит изменений и выгрузок, интеграционные выгрузки для 1С, единый формат ошибок с `correlation_id`, OpenAPI/Swagger.

## Быстрый запуск через Docker

```bash
cd backend
docker compose up --build
```

Контейнер `api` сам применяет миграции, загружает seed и запускает сервер:

- API: http://localhost:8000/api/v1
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

Остановка:

```bash
docker compose down
# с удалением данных БД:
docker compose down -v
```

## Локальный запуск

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements-dev.txt

# Вариант 1: PostgreSQL из docker compose
docker compose up -d db
set DATABASE_URL=postgresql+psycopg://pvz:pvz@localhost:5432/pvz

# Вариант 2: SQLite для быстрого старта
set DATABASE_URL=sqlite:///./pvz_dev.db

alembic upgrade head
python -m app.seeds.seed
uvicorn app.main:app --reload --port 8000
```

Переменные окружения — в `.env.example`. Минимально нужно задать `SECRET_KEY` и `DATABASE_URL`.

## Демо-пользователи

Пароль у всех: `Passw0rd!`

| Логин | Роль | Ограничение |
|---|---|---|
| `operator1` | Оператор ПВЗ | ПВЗ Москва-1 |
| `pvz_admin1` | Администратор ПВЗ | ПВЗ Москва-1 + его тарифы |
| `supervisor_msk` | Супервайзер региона | Москва |
| `supervisor_spb` | Супервайзер региона | Санкт-Петербург |
| `analyst` | Операционный аналитик | все ПВЗ, отчёты и выгрузки |
| `finance` | Финансовый контролёр | тарифы, затраты, финанализ, аудит |
| `geoanalyst` | Геоаналитик | геоданные и анализ зон |

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"analyst","password":"Passw0rd!"}'
```

Полученный `access_token` передаётся как `Authorization: Bearer <token>`.

## Роли и доступ

Права проверяются на каждом эндпойнте, данные фильтруются по ПВЗ/региону.

| Роль | Данные | Основные действия |
|---|---|---|
| `operator` | свой ПВЗ | регистрация операций, отчёт/статус своего ПВЗ, свой журнал ошибок |
| `pvz_admin` | свой ПВЗ | отчёты, финансы, тарифы и затраты своей точки, аудит своей точки |
| `supervisor` | свой регион | отчёты, региональная сводка, финансы региона, просмотр карты и её экспорт |
| `analyst` | все ПВЗ | все отчёты, KPI, CSV, финансы (чтение), карта и гео-экспорт |
| `finance` | все ПВЗ | тарифы, затраты, финансовая отчётность, аудит |
| `geoanalyst` | все ПВЗ | геоданные, анализ пересечений, гео-экспорт |

Ошибки: `401` — нет/невалидный токен, `403` — роль или чужой ПВЗ/регион. Выход (`POST /auth/logout`) инкрементирует `token_version` пользователя, поэтому все ранее выданные JWT отзываются.

## Расчётные правила

### Операции и расписание
- Типы: `in`, `out`, `return`.
- Время хранится в UTC; расписание интерпретируется в часовом поясе `TIMEZONE` (по умолчанию `Europe/Moscow`). Наивное время клиента трактуется как локальное время ПВЗ.
- Операция принимается только в интервале `[open_time, close_time)` и только в день, для которого есть расписание (`weekday` 0–6).
- Валидации: обязательные поля, `quantity > 0`, существование ПВЗ, допустимый тип, наличие расписания, `open_time < close_time`, `weekday ∈ 0..6`, попадание в рабочие часы.
- Идемпотентность по `op_id`: повтор возвращает существующую операцию со статусом `200` и `duplicate=true`, дубль не создаётся.
- Отклонённые операции пишутся в `problem_rows` с кодом `UNKNOWN_PVZ`, `INVALID_TYPE`, `OUT_OF_SCHEDULE`, `NO_SCHEDULE`, `INVALID_SCHEDULE`.

### Загрузка
- `ops_per_hour = SUM(quantity)` операций за локальный час.
- `load = ops_per_hour / capacity_per_hour`.
- `overload = load > 1.0`.
- Пустые часы внутри расписания возвращаются с `ops=0`, `load=0.0`.
- День без расписания → сообщение `NO_SCHEDULE`; отсутствие ёмкости → `load=null`, статус `NO_CAPACITY`.
- Весь расчёт выполняется одним сервисом `app/services/load_calculator.py`; отчёт, KPI, CSV, 1С и финанализ используют его результаты.

### KPI
Пять метрик (`GET /api/v1/kpi`):
1. доля рабочих часов с перегрузкой — цель ≤ 10%;
2. средняя загрузка в часы пик — цель 70–90%;
3. доля часов с загрузкой ниже 30% — цель ≤ 20%;
4. точность расчёта загрузки — 100% на тестовых данных;
5. правильность отчёта/CSV — 100% проверенных строк.

Пиковые часы задаются `PEAK_HOURS` или параметром `peak_hours=18,19,20`. Сравнение T1/T2 — `GET /api/v1/kpi/compare`.

### Финансы
- `revenue = Σ(quantity × tariff_type)`; тариф выбирается по дате операции.
- `costs = fixed + variable × total_ops`; постоянные статьи затрат пропорционально распределяются по дням периода действия статьи.
- `margin = revenue − costs`, `profitability = margin / revenue`, `ROI = (revenue − costs) / costs`.
- `margin < 0` — убыточная точка.
- Нет тарифов → `TARIFFS_MISSING`; нет статей затрат → предупреждение `COSTS_INCOMPLETE`.

### Геоаналитика
- `lat ∈ [-90, 90]`, `lon ∈ [-180, 180]`, `radius_m > 0`.
- Расстояние — haversine, пересечение — площадь пересечения окружностей, доля — от меньшей зоны.
- Порог по умолчанию `0.3`, `K=3`. Кластеры — компоненты связности графа пересечений; ПВЗ считается «невыгодной локацией», если пересекается с `K` и более зонами.
- Неполные геоданные помечаются и исключаются из анализа пересечений.
- Экспорт: `GET /api/v1/pvz/zones/export?format=csv|json`.

## Единый формат ошибок

```json
{
  "error": {
    "code": "OUT_OF_SCHEDULE",
    "message": "Операция вне рабочих часов",
    "details": {"problem_row_id": 12},
    "correlation_id": "6f3f0c2e-..."
  }
}
```

`correlation_id` можно передать в заголовке `X-Correlation-ID`; он возвращается в ответе и сохраняется в журнале ошибок/аудите.

## Интеграция с 1С

- `GET /api/v1/integration/1c/operations` — операции в JSON/CSV, фильтры `date_from`, `date_to`, `pvz_id`, `region`, `format`.
- `GET /api/v1/integration/1c/load` — агрегаты загрузки в JSON/CSV.
- Авторизация: JWT пользователя с правом чтения либо заголовок `X-Integration-Key` при заданном `INTEGRATION_API_KEY`.
- Идемпотентность повторной загрузки обеспечивается стабильным `op_id`.
- Подробный контракт: [`docs/api-contract.md`](docs/api-contract.md).

## Тесты

```bash
cd backend
pytest
# только производительность:
pytest -m perf
# с покрытием:
pytest --cov=app
```

Тесты используют SQLite in-memory и не требуют запущенного PostgreSQL. Покрыты: валидации UC1, идемпотентность, журнал ошибок, расчёт загрузки, пустые часы, KPI, CSV, роли, финансы, тарифы/затраты, аудит, геоданные, пересечения, 1С-выгрузки и производительность.

## Производительность

Цели ТЗ и проверки в `tests/integration/test_performance.py`:

| Операция | Цель |
|---|---|
| Отчёт по 200+ операциям | ≤ 2 с |
| Финансовый отчёт по 100+ ПВЗ | ≤ 3 с |
| Анализ 100+ ПВЗ | ≤ 5 с |
| Карта зон (выдача данных) | ≤ 2 с |

## Структура

```
backend/
  app/
    api/v1/            # роутеры, тонкий слой
    core/              # конфиг, JWT, роли, ошибки, время
    db/                # engine/session
    models/            # pvz, schedule, operations, problem_rows,
                       # tariffs, costs, audit_log, users
    schemas/           # Pydantic-схемы
    services/          # load, kpi, finance, geo, csv, audit
    use_cases/         # UC1–UC7 отдельными классами
    seeds/             # seed-набор (≥200 операций)
  alembic/             # миграции
  tests/               # unit, integration, perf
  docs/                # контракт API и матрица приёмки
  docker-compose.yml
  Dockerfile
```

## Документация

- Swagger/OpenAPI: `http://localhost:8000/docs`
- Контракт API и 1С: [`docs/api-contract.md`](docs/api-contract.md)
- Матрица приёмки UC/ТЗ → эндпойнт → тест: [`docs/acceptance.md`](docs/acceptance.md)
