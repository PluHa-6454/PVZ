# Контракт API v1.0

Версия контракта: **1.0**. Базовый префикс: `/api/v1`. Формат — JSON (UTF-8), кроме CSV-выгрузок.

## 1. Общие правила

### Авторизация
- `Authorization: Bearer <JWT>` для пользовательских эндпойнтов.
- `X-Integration-Key: <key>` — для выгрузок 1С, если задан `INTEGRATION_API_KEY`.
- JWT содержит `sub`, `role`, `pvz_id`, `region`, `ver`, `exp`.
- `POST /auth/logout` инкрементирует `token_version`; старые токены перестают приниматься (`401`).

### Дата и время
- В JSON API даты — `YYYY-MM-DD`, время — ISO 8601.
- Операции хранятся в UTC; в ответах `ts` возвращается с offset (`+00:00`).
- Расписание и группировка по часам выполняются в часовом поясе `TIMEZONE` (по умолчанию `Europe/Moscow`).
- В CSV дата — `YYYY-MM-DD`, час — целое `0..23`.

### Ошибки
Единый конверт:

```json
{
  "error": {
    "code": "UNKNOWN_PVZ",
    "message": "ПВЗ с id=9999 не найден",
    "details": {"problem_row_id": 41},
    "correlation_id": "a3f4..."
  }
}
```

Коды: `UNKNOWN_PVZ`, `INVALID_TYPE`, `OUT_OF_SCHEDULE`, `NO_SCHEDULE`, `DUPLICATE_IGNORED`, `INVALID_QUANTITY`, `INVALID_SCHEDULE`, `VALIDATION_ERROR`, `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`, `TARIFFS_MISSING`, `COSTS_INCOMPLETE`, `INTERNAL_ERROR`.

HTTP: `400/422` — данные, `401` — нет токена, `403` — нет прав, `404` — не найдено, `409` — конфликт/дубль, `500` — внутренняя ошибка.

`X-Correlation-ID` принимается и возвращается; при отсутствии генерируется сервером.

### Пагинация
Параметры `page` (с 1), `page_size` (1–1000). Ответы списков содержат `items`, `total`, `page`, `page_size`, `pages`.

---

## 2. UC1 — операции

### `POST /operations`

```json
{
  "op_id": "op-2026-11-30-0001",
  "pvz_id": 1,
  "type": "out",
  "ts": "2026-11-30T18:30:00+03:00",
  "quantity": 1,
  "comment": "Выдача заказа"
}
```

Успех `201`:

```json
{
  "operation": {
    "id": 10,
    "op_id": "op-2026-11-30-0001",
    "pvz_id": 1,
    "type": "out",
    "ts": "2026-11-30T15:30:00+00:00",
    "quantity": 1,
    "comment": "Выдача заказа",
    "created_at": "2026-11-30T15:30:01+00:00"
  },
  "duplicate": false,
  "message": "Операция зарегистрирована",
  "correlation_id": "..."
}
```

Повтор с тем же `op_id` → `200`, `duplicate=true`, дубль не создаётся. Отклонённая операция → `422` и запись в `problem_rows`.

### `GET /problem-rows`
Фильтры: `pvz_id`, `code`, `status`, `date_from`, `date_to`, `page`, `page_size`.

### `PATCH /problem-rows/{id}`
```json
{"status": "PROCESSED"}
```
Статусы: `NEW`, `PROCESSED`, `IGNORED`.

---

## 3. UC2–UC4 — отчёты и CSV

### `GET /reports/load`
Параметры: `date_from`, `date_to`, `pvz_id`, `region`, `op_type` (`in|out|return`), `page`, `page_size`, `sort_by` (`pvz_id|date|hour|ops|capacity|load|overload|status`), `order` (`asc|desc`).

Строка отчёта:

```json
{
  "pvz_id": 1,
  "pvz_name": "ПВЗ Москва-1",
  "region": "Москва",
  "date": "2026-11-30",
  "hour": 18,
  "ops": 5,
  "capacity": 10.0,
  "load": 0.5,
  "overload": false,
  "status": "OK"
}
```

Статусы: `OK`, `NO_CAPACITY`. Дни без расписания возвращаются в `messages` с кодом `NO_SCHEDULE`.

### `GET /reports/load/heatmap`
Возвращает `cells`, `hours`, `dates`, `messages` для визуализации «час × день». Максимальный диапазон — 62 дня.

### `GET /reports/region/summary`
Параметры: `date_from`, `date_to`, `region`. Супервайзер ограничен своим регионом. Возвращает сравнение и рейтинг ПВЗ, интервалы перегрузки.

### `GET /reports/load/export`
CSV (UTF-8), заголовок строго:

```csv
pvz_id,date,hour,ops,capacity,load
1,2026-11-30,18,5,10,0.5
```

Пустая выборка — только заголовок. Разделитель — `CSV_DELIMITER` (по умолчанию `,`).

---

## 4. KPI

### `GET /kpi`
Параметры: `date_from`, `date_to`, `pvz_id`, `region`, `peak_hours` (`18,19,20`).

```json
{
  "metrics": [
    {"name": "overload_share", "value": 0.0, "unit": "%", "target": "не более 10%", "compliant": true},
    {"name": "avg_peak_load", "value": 55.2, "unit": "%", "target": "70–90%", "compliant": false},
    {"name": "low_load_share", "value": 42.0, "unit": "%", "target": "не более 20%", "compliant": false},
    {"name": "calculation_accuracy", "value": 100.0, "unit": "%", "target": "100% на тестовых данных", "compliant": true},
    {"name": "report_csv_correctness", "value": 100.0, "unit": "%", "target": "100% проверенных строк", "compliant": true}
  ]
}
```

### `GET /kpi/compare`
Параметры: `period1_from`, `period1_to`, `period2_from`, `period2_to`, `pvz_id`, `region`, `peak_hours`.

---

## 5. UC5 — карта зон

### `GET /pvz/zones`
Фильтры: `region`, `pvz_id`. Возвращает `items` (полные геоданные) и `incomplete`.

```json
{
  "items": [
    {"pvz_id": 1, "name": "ПВЗ Москва-1", "region": "Москва", "address": "...",
     "lat": 55.76, "lon": 37.60, "radius_m": 1200, "geo_complete": true, "missing_fields": []}
  ],
  "incomplete": [
    {"pvz_id": 5, "name": "ПВЗ Москва-5", "geo_complete": false, "missing_fields": ["lat", "lon", "radius_m"]}
  ]
}
```

### `POST /pvz/zones/analyze`
Доступно `geoanalyst`.

```json
{"region": "Москва", "pvz_ids": [1, 2], "threshold": 0.3, "k": 3}
```

Ответ содержит `zones`, `pairs` (distance, overlap area, share, above_threshold), `clusters`, `unprofitable`, `incomplete`, `messages`.

### `GET /pvz/zones/export`
Параметры: `format=csv|json`, `region`, `pvz_id`, `threshold`, `k`.

CSV-заголовок:

```csv
pvz_id,name,region,lat,lon,radius_m,geo_complete,overlaps_count,max_overlap_share,cluster_id,unprofitable,recommendation
```

### `PATCH /pvz/zones/{pvz_id}/geo`
Только `geoanalyst`:

```json
{"lat": 55.75, "lon": 37.61, "radius_m": 1200}
```

Можно передать `null`, чтобы пометить геоданные неполными. Валидация диапазонов обязательна.

---

## 6. UC6–UC7 — финансы, тарифы, затраты

### `GET /finance/efficiency`
Параметры: `date_from`, `date_to`, `pvz_id`, `region`.

Строка: `revenue`, `fixed_costs`, `variable_costs`, `costs`, `margin`, `profitability`, `roi`, `unprofitable`, `status`, `warnings`.

### Тарифы
- `GET /pvz/{pvz_id}/tariffs`
- `POST /pvz/{pvz_id}/tariffs` — новая версия; открытый предыдущий тариф закрывается за день до `valid_from`.
- `GET /tariffs/{tariff_id}/history`

```json
{
  "valid_from": "2026-12-01",
  "valid_to": null,
  "tariff_in": 14,
  "tariff_out": 18,
  "tariff_return": 9.5
}
```

Тарифы и затраты не могут быть отрицательными. Пересечение периодов → `409`.

### Затраты
- `GET /pvz/{pvz_id}/costs`
- `POST /costs`
- `PATCH /costs/{cost_id}`
- `DELETE /costs/{cost_id}`

```json
{
  "pvz_id": 1,
  "name": "Аренда",
  "kind": "fixed",
  "amount": 40000,
  "period_from": "2026-11-01",
  "period_to": "2026-12-31"
}
```

`kind`: `fixed` (сумма за период, распределяется по дням) или `variable` (ставка за операцию).

### `GET /audit-log`
Доступ: `finance` (все записи), `pvz_admin` (только свой ПВЗ). Фильтры: `entity`, `action`, `pvz_id`, `user_id`, `date_from`, `date_to`.

---

## 7. Интеграция с 1С

### `GET /integration/1c/operations`

Параметры: `date_from`, `date_to`, `pvz_id`, `region`, `format=json|csv`.

JSON:

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-12-01T12:00:00+00:00",
  "date_from": "2026-11-24",
  "date_to": "2026-12-01",
  "items": [
    {
      "op_id": "seed-1-2026-11-30-18-0",
      "pvz_id": 1,
      "pvz_name": "ПВЗ Москва-1",
      "region": "Москва",
      "type": "out",
      "ts": "2026-11-30T15:00:00+00:00",
      "quantity": 1,
      "comment": ""
    }
  ],
  "total": 1
}
```

CSV-заголовок:

```csv
op_id,pvz_id,pvz_name,region,type,ts,quantity,comment
```

Правила для 1С:
- `op_id` — стабильный ключ идемпотентности; повторная загрузка не создаёт дублей.
- `ts` — ISO 8601 с offset.
- `type` — только `in`, `out`, `return`.
- `quantity` — целое > 0.
- Кодировка UTF-8, разделитель `,` (настраивается на стороне backend).
- Ошибочные строки не должны прерывать импорт; протокол ошибок ведётся на стороне 1С по `op_id`.

### `GET /integration/1c/load`

Параметры те же. JSON `fields`:

```json
["pvz_id", "date", "hour", "ops", "capacity", "load", "overload", "status"]
```

CSV-заголовок:

```csv
pvz_id,date,hour,ops,capacity,load,overload,status
```

`status`: `OK`, `NO_CAPACITY`; дни без расписания передаются в `messages` (JSON) с кодом `NO_SCHEDULE`. `load` и `capacity` могут быть пустыми при отсутствии ёмкости.

### Коды ошибок импорта (для 1С)

| Код | Причина |
|---|---|
| `UNKNOWN_PVZ` | ПВЗ отсутствует в справочнике |
| `INVALID_TYPE` | Тип не in/out/return |
| `OUT_OF_SCHEDULE` | Время вне рабочих часов |
| `NO_SCHEDULE` | На дату нет расписания |
| `DUPLICATE_IGNORED` | Повтор `op_id`, дубль не создан |
| `VALIDATION_ERROR` | Ошибка формата полей |

## 8. Стабильность контракта

Состав полей CSV и JSON-выгрузок для 1С фиксирован в этой версии. Изменения оформляются как новая версия контракта с сохранением обратной совместимости или явным уведомлением 1С-разработчика.
