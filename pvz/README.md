# PVZ Monitor — фронтенд

React 19 + Vite 8 + Recharts + Leaflet. Работает с FastAPI-бэкендом из соседнего каталога `backend/`.

## Запуск

```bash
cd pvz
npm install
npm run dev
```

Откройте http://localhost:5173. Vite проксирует `/api` на `http://127.0.0.1:8000`, поэтому сначала запустите бэкенд:

```bash
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

## Демо-вход

Пароль для всех пользователей: `Passw0rd!`

`analyst`, `operator1`, `pvz_admin1`, `supervisor_msk`, `supervisor_spb`, `finance`, `geoanalyst`.

## Команды

```bash
npm run lint      # ESLint
npm run build     # сборка в dist/
npm run preview   # предпросмотр сборки
```

## Структура

```
src/
├── api/          # fetch-клиент и эндпойнты
├── auth/         # JWT-контекст и матрица ролей
├── components/   # LoginPage, Sidebar, Topbar, StatCard, Toast, StatePanel
├── pages/        # Операции, Загрузка, Финансы, Карта зон
├── utils/        # даты Europe/Moscow, деньги, CSV
├── App.jsx
└── main.jsx
```

## Особенности

- JWT хранится в `localStorage` (`pvz-monitor-token-v1`); на `401` токен сбрасывается.
- Разделы меню и стартовая страница зависят от роли.
- Операции: `op_id = <заказ>#<тип>-<timestamp>`, проверка истории заказа через `op_id_prefix`.
- Загрузка: `GET /reports/load/heatmap`, тепловая карта и показатели считаются из `cells`.
- Финансы: `GET /finance/efficiency`, график — 6 запросов по месяцам.
- Карта: Leaflet + OSM, `GET /pvz/zones`, анализ пересечений — только `geoanalyst`.

Полная документация по проекту, ролям, API и устранению неполадок — в [корневом README](../README.md).
