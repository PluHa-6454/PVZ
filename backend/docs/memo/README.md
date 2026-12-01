# Памятка по backend (PDF)

Готовая памятка: [`ПВЗ_Backend_Памятка_v1.0.pdf`](ПВЗ_Backend_Памятка_v1.0.pdf). Копия лежит в корне проекта: `../../ПВЗ_Backend_Памятка_v1.0.pdf`.

## Что внутри

- объяснение системы и формул `load`, KPI, финансов;
- архитектура и модель данных (SVG-схемы);
- роли и матрица доступа;
- запуск с нуля и работа со Swagger;
- UC1–UC7 с реальными скриншотами ответов API;
- демонстрационные визуализации отчёта, KPI, региональной сводки, карты зон, финансов и тарифов;
- ошибки, correlation_id, аудит и контракт 1С;
- тесты, производительность и чек-лист приёмки;
- шпаргалка по эндпойнтам и FAQ.

## Как пересобрать

Нужны: запущенный API с seed-данными, Python-зависимости из `requirements-dev.txt`, Microsoft Edge (Playwright запускает его через `channel="msedge"`).

```bash
cd backend
docker compose up -d
.venv\Scripts\python -m pip install -r requirements-dev.txt

# 1. Скриншоты Swagger уже лежат в assets/.
#    При необходимости их можно переснять через /docs вручную.

# 2. Демонстрационные визуализации из реальных ответов API
python docs/memo/build_demo.py

# 3. Сборка PDF
python docs/memo/build_memo.py
```

`build_demo.py` и `build_memo.py` используют даты `2026-11-24 … 2026-11-30` — это период seed-набора, на котором снята памятка. Если seed пересоздан с другими датами, поправьте `DATE_FROM` / `DATE_TO` в `build_demo.py` и текстовые даты в `build_memo.py`.

## Файлы

- `build_demo.py` — собирает HTML-визуализации из API и делает скриншоты.
- `build_memo.py` — собирает HTML-памятку и печатает PDF через Edge.
- `assets/` — скриншоты Swagger, терминала и демонстрационные визуализации.
- `demo.html` и `terminal.html` — промежуточные HTML-макеты.
