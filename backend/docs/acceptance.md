# Матрица приёмки backend

Трассируемость «требование ТЗ / UC → реализация → проверка». Все проверки автоматизированы в `pytest`, кроме ручного просмотра Swagger.

## 1. Сценарии UC1–UC7

| UC | Реализация (use case) | Эндпойнты | Тесты |
|---|---|---|---|
| UC1 Регистрация операции | `app/use_cases/uc1_register_operation.py` | `POST /api/v1/operations`, `GET/PATCH /api/v1/problem-rows` | `tests/integration/test_operations.py` |
| UC2 Отчёт «Загрузка ПВЗ» | `uc2_load_report.py` | `GET /api/v1/reports/load`, `/reports/load/heatmap` | `test_reports.py` |
| UC3 Анализ региона | `uc3_region_report.py` | `GET /api/v1/reports/region/summary` | `test_reports.py::test_region_summary` |
| UC4 Экспорт CSV | `uc4_export_csv.py` | `GET /api/v1/reports/load/export` | `test_reports.py::test_csv_matches_report` |
| UC5 Карта зон | `uc5_geo_zones.py`, `services/geo_analyzer.py` | `GET /api/v1/pvz/zones`, `POST .../analyze`, `GET .../export`, `PATCH .../{id}/geo` | `test_zones.py`, `tests/unit/test_geo.py` |
| UC6 Финансы | `uc6_finance.py`, `services/finance_calculator.py` | `GET /api/v1/finance/efficiency` | `test_finance_tariffs.py::test_finance_formulas` |
| UC7 Тарифы и затраты | `uc7_tariffs_costs.py` | `/api/v1/pvz/{id}/tariffs`, `/api/v1/costs`, `/api/v1/audit-log` | `test_finance_tariffs.py`, `test_auth_and_rbac.py` |

## 2. Требования backend-раздела ТЗ

| ТЗ | Требование | Реализация | Проверка |
|---|---|---|---|
| 3.1 | Каркас FastAPI + SQLAlchemy + Alembic + PostgreSQL + Docker Compose + README | `app/`, `alembic/`, `docker-compose.yml`, `README.md` | `alembic upgrade head`, `docker compose up` |
| 3.2 | 7 таблиц: pvz, schedule, operations, problem_rows, tariffs, costs, audit_log; ключи, ограничения, индексы (+ служебная `users` для JWT) | `app/models/`, миграция `0c509d5de4a5` | `tests/conftest.py::dataset`, миграция на чистой БД |
| 3.3 | Миграции и seed ≥200 операций, расписания, ёмкости, тарифы, затраты, геоданные, ошибочные строки, пустые часы, дни без расписания | `app/seeds/seed.py`, `alembic/` | seed: 10 ПВЗ, ~5900 операций, 4 проблемные строки |
| 3.4 | JWT, хеширование паролей, 6 ролей, ограничение по ПВЗ/региону | `core/security.py`, `core/permissions.py`, `core/dependencies.py` | `test_auth_and_rbac.py` |
| 3.5 | POST /operations, 6+ валидаций, идемпотентность, коды ошибок, correlation_id | `uc1_register_operation.py` | `test_operations.py` (6 сценариев) |
| 3.6 | Журнал problem_rows с 4 кодами и фильтрами | `models/problem_row.py`, `api/v1/problem_rows.py` | `test_invalid_type...`, `test_no_schedule_day`, `test_problem_row_status_update` |
| 3.7 | Агрегация по часам/дням, load, перегрузка, пустые часы, NO_SCHEDULE | `services/load_calculator.py` | `test_load_report_empty_hours_and_totals`, `test_no_schedule_message` |
| 3.8 | 5 KPI, фильтры, сравнение T1/T2 | `services/kpi_calculator.py`, `use_cases/kpi.py` | `test_kpi_five_metrics_and_compare` |
| 3.9 | Отчёт «Загрузка ПВЗ», фильтры, итоги, сортировка, пагинация, регион | `api/v1/reports.py`, `uc2`, `uc3` | `test_report_filters...`, `test_region_summary`, `test_empty_report_is_safe` |
| 3.10 | CSV: 6 полей, UTF-8, совпадение с отчётом, пустая выборка | `services/csv_exporter.py`, `uc4` | `test_csv_matches_report`, `test_empty_csv_contains_header_only` |
| 3.11 | Тарифы/затраты с историей, revenue/costs/margin/profitability/ROI, убыточные точки, запрет отрицательных | `uc7`, `finance_calculator.py`, `audit_log` | `test_tariff_versioning_and_history`, `test_negative_tariff_rejected`, `test_cost_crud_and_audit` |
| 3.12 | Выгрузки для 1С operations/load JSON+CSV, фильтры, UTF-8, стабильные поля | `api/v1/integration_1c.py` | `test_integration_1c.py` |
| 3.13 | Геоданные lat/lon/radius, валидация, неполные данные | `models/pvz.py`, `uc5` | `test_geo_update_validation_and_audit`, `test_zones_list_and_scope` |
| 3.14 | GET /pvz/zones с фильтрами и полнотой геоданных | `api/v1/zones.py`, `uc5` | `test_zones_list_and_scope` |
| 3.15 | POST /pvz/zones/analyze: haversine, доля, порог 30%, K=3, кластеры, флаг | `services/geo_analyzer.py`, `uc5` | `test_zone_analysis_clusters_and_permissions`, `tests/unit/test_geo.py` |
| 3.16 | Гео-отчёт CSV/JSON | `uc5.export` | `test_zone_export_csv_and_json` |
| 3.17 | Права на гео: геоаналитик полный, супервайзер регион, аналитик просмотр/экспорт, остальные без доступа | `core/permissions.py`, `api/v1/zones.py` | `test_zone_analysis...`, `test_zones_list_and_scope`, `test_auth_and_rbac.py` |
| 3.18 | audit_log изменений и выгрузок, просмотр для администратора и финаналитика | `services/audit_service.py`, `api/v1/audit.py` | `test_cost_crud_and_audit`, `test_geo_update_validation_and_audit`, `test_pvz_admin_sees_only_own_audit` |
| 3.19 | Единые ошибки, correlation_id, OpenAPI, README | `core/errors.py`, `app/main.py`, `/docs`, `README.md` | ручная проверка Swagger + `X-Correlation-ID` в ответах |
| 3.20 | Производительность и unit/integration тесты | `tests/` | `pytest`, `test_performance.py` |

## 3. Критерии приёмки релиза 1.0 (backend-часть)

| № | Критерий | Статус |
|---|---|---|
| 1 | 7 таблиц, миграции на чистой БД, seed ≥200 операций, координаты и радиусы | ✔ |
| 2 | in/out/return, 6+ валидаций, идемпотентность, журнал ошибок | ✔ |
| 3 | load, флаг перегрузки, пустые часы, NO_SCHEDULE, 5 KPI | ✔ |
| 4 | Отчёт с 4 фильтрами, heatmap, региональная сводка | ✔ |
| 5 | CSV: 6 полей, UTF-8, совпадает с отчётом | ✔ |
| 6 | Тарифы/затраты с историей, revenue/costs/margin/profitability/ROI, убыточные точки | ✔ |
| 7 | 6 ролей, ограничение по ПВЗ/региону, 401/403 | ✔ |
| 8 | 1С: JSON/CSV-выгрузки, стабильные поля, идемпотентность по op_id на стороне 1С | ✔ (backend-часть) |
| 9 | Гео: зоны, радиусы, пересечения, порог 30%, K=3, кластеры, флаг, CSV/JSON | ✔ |
| 10 | Производительность в пределах целей ТЗ | ✔ (`pytest -m perf`) |

## 4. Ручная проверка

```bash
cd backend
pytest
pytest -m perf
uvicorn app.main:app --port 8000
# открыть http://localhost:8000/docs
```

Демо-сценарий:
1. Войти как `operator1`, зарегистрировать операцию; повторить запрос — получить `duplicate=true`.
2. Отправить операцию вне расписания — увидеть `OUT_OF_SCHEDULE` и запись в журнале.
3. Войти как `analyst`, открыть отчёт, heatmap, KPI, выгрузить CSV.
4. Войти как `supervisor_msk`, открыть региональную сводку.
5. Войти как `geoanalyst`, открыть карту, выполнить анализ пересечений, выгрузить гео-отчёт.
6. Войти как `finance`, проверить финанализ, создать тариф и статью затрат, открыть аудит.
