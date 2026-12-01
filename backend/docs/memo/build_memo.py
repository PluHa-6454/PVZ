from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
ASSETS = HERE / "assets"


def esc(value: object) -> str:
    import html

    return html.escape(str(value))


def img(name: str, caption: str, cls: str = "visual") -> str:
    return (
        f"<figure class='{cls}'><img src='assets/{name}' alt='{esc(caption)}'>"
        f"<figcaption>{esc(caption)}</figcaption></figure>"
    )


def code(text: str, lang: str = "") -> str:
    # В исходных строках новые строки записаны как \n; превращаем их в реальные.
    text = text.replace("\\n", "\n")
    return f"<pre class='code {lang}'><code>{esc(text)}</code></pre>"


def callout(title: str, text: str, kind: str = "info") -> str:
    return f"<div class='callout {kind}'><b>{esc(title)}</b><span>{text}</span></div>"


def table(headers: list[str], rows: list[list[str]], cls: str = "") -> str:
    head = "".join(f"<th>{esc(item)}</th>" for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
    )
    return f"<table class='{cls}'><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def svg_box(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    lines: list[str],
    fill: str,
    stroke: str,
) -> str:
    parts = [
        f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='13' fill='{fill}' stroke='{stroke}' stroke-width='1.6'/>",
        f"<text x='{x + 14}' y='{y + 24}' font-family='Segoe UI, Arial' font-size='14' font-weight='700' fill='#101828'>{esc(title)}</text>",
    ]
    for index, line in enumerate(lines):
        parts.append(
            f"<text x='{x + 14}' y='{y + 46 + index * 17}' font-family='Segoe UI, Arial' font-size='11' fill='#475467'>{esc(line)}</text>"
        )
    return "".join(parts)


def architecture_svg() -> str:
    return f"""
<svg viewBox='0 0 1100 700' xmlns='http://www.w3.org/2000/svg' class='diagram'>
  <defs>
    <marker id='arrow' markerWidth='10' markerHeight='10' refX='8' refY='3' orient='auto'>
      <path d='M0,0 L0,6 L9,3 z' fill='#667085'/>
    </marker>
  </defs>
  <rect width='1100' height='700' fill='#ffffff'/>
  <text x='40' y='32' font-family='Segoe UI, Arial' font-size='20' font-weight='800' fill='#101828'>Архитектура backend</text>
  <text x='40' y='54' font-family='Segoe UI, Arial' font-size='12' fill='#667085'>Один расчётный сервис загрузки используется отчётами, KPI, CSV, 1С и финансами</text>

  {svg_box(40, 80, 250, 70, 'React SPA', ['экраны по ролям', '(frontend, вне backend)'], '#f8fafc', '#cbd5e1')}
  {svg_box(315, 80, 250, 70, 'Swagger UI', ['/docs — проверка API', 'в браузере'], '#eff8ff', '#b2ddff')}
  {svg_box(590, 80, 250, 70, '1С:Предприятие', ['импорт JSON/CSV', 'через /integration/1c'], '#fdf4ff', '#e9d7fe')}
  <line x1='165' y1='150' x2='165' y2='190' stroke='#667085' stroke-width='1.6' marker-end='url(#arrow)'/>
  <line x1='440' y1='150' x2='440' y2='190' stroke='#667085' stroke-width='1.6' marker-end='url(#arrow)'/>
  <line x1='715' y1='150' x2='715' y2='190' stroke='#667085' stroke-width='1.6' marker-end='url(#arrow)'/>

  <rect x='40' y='190' width='1020' height='300' rx='20' fill='#f8fbff' stroke='#84caff' stroke-width='2'/>
  <text x='62' y='220' font-family='Segoe UI, Arial' font-size='17' font-weight='800' fill='#175cd3'>FastAPI · /api/v1</text>
  <text x='870' y='220' font-family='Segoe UI, Arial' font-size='11' fill='#667085'>JWT · RBAC · data scope</text>

  {svg_box(62, 240, 150, 74, 'Auth & RBAC', ['вход, роли', 'ограничение ПВЗ'], '#ffffff', '#b2ddff')}
  {svg_box(226, 240, 150, 74, 'UC1', ['операции', 'problem_rows'], '#ffffff', '#b2ddff')}
  {svg_box(390, 240, 150, 74, 'UC2–UC4', ['отчёты, heatmap', 'CSV'], '#ffffff', '#b2ddff')}
  {svg_box(554, 240, 150, 74, 'UC5', ['зоны, пересечения', 'гео-отчёт'], '#ffffff', '#b2ddff')}
  {svg_box(718, 240, 150, 74, 'UC6', ['выручка, маржа', 'ROI'], '#ffffff', '#b2ddff')}
  {svg_box(882, 240, 150, 74, 'UC7', ['тарифы, затраты', 'аудит'], '#ffffff', '#b2ddff')}

  {svg_box(62, 344, 280, 76, 'Load Calculator', ['ops_per_hour · load = ops / capacity', 'перегрузка load > 1,0'], '#ecfdf3', '#a6f4c5')}
  {svg_box(356, 344, 150, 76, 'KPI', ['5 метрик', 'T1 / T2'], '#ffffff', '#b2ddff')}
  {svg_box(520, 344, 150, 76, 'Finance', ['revenue · costs', 'margin · ROI'], '#ffffff', '#b2ddff')}
  {svg_box(684, 344, 150, 76, 'Geo Analyzer', ['haversine', 'кластеры'], '#ffffff', '#b2ddff')}
  {svg_box(848, 344, 184, 76, 'CSV / Audit', ['экспорт, correlation_id', 'журнал изменений'], '#ffffff', '#b2ddff')}

  <line x1='550' y1='490' x2='550' y2='530' stroke='#667085' stroke-width='2' marker-end='url(#arrow)'/>
  {svg_box(330, 530, 440, 125, 'PostgreSQL', ['pvz · schedule · operations · problem_rows', 'tariffs · costs · audit_log · users', 'индексы по периоду, ПВЗ, типу и региону'], '#f4f3ff', '#d9d6fe')}
  {svg_box(60, 530, 230, 125, 'Alembic + seed', ['2 миграции', 'seed: 10 ПВЗ, 5958 операций', 'идемпотентный запуск'], '#f8fafc', '#cbd5e1')}
  {svg_box(810, 530, 230, 125, 'Docker Compose', ['api + PostgreSQL', 'миграции и seed', 'порты 8000 / 5432'], '#f8fafc', '#cbd5e1')}
  <line x1='290' y1='592' x2='330' y2='592' stroke='#667085' stroke-width='1.5' marker-end='url(#arrow)'/>
  <line x1='770' y1='592' x2='810' y2='592' stroke='#667085' stroke-width='1.5' marker-end='url(#arrow)'/>
</svg>
"""


def er_svg() -> str:
    return f"""
<svg viewBox='0 0 1100 760' xmlns='http://www.w3.org/2000/svg' class='diagram'>
  <defs>
    <marker id='er1' markerWidth='8' markerHeight='8' refX='7' refY='3' orient='auto'><path d='M0,0 L0,6 L8,3 z' fill='#98a2b3'/></marker>
  </defs>
  <rect width='1100' height='760' fill='#ffffff'/>
  <text x='30' y='30' font-family='Segoe UI, Arial' font-size='20' font-weight='800' fill='#101828'>Модель данных: 7 предметных таблиц + users</text>

  {svg_box(30, 55, 250, 155, 'users', ['id PK', 'username UQ', 'password_hash', 'role · pvz_id FK · region', 'token_version'], '#eff8ff', '#b2ddff')}
  {svg_box(390, 55, 280, 205, 'pvz', ['id PK', 'name · region · address', 'capacity_per_hour', 'lat · lon · radius_m', 'created_at / updated_at'], '#ecfdf3', '#a6f4c5')}
  {svg_box(780, 55, 290, 155, 'tariffs', ['id PK · pvz_id FK', 'valid_from / valid_to', 'tariff_in / out / return', '>= 0, версии периода'], '#f4f3ff', '#d9d6fe')}

  {svg_box(30, 280, 250, 135, 'schedule', ['id PK · pvz_id FK', 'weekday 0..6', 'open_time < close_time', 'UNIQUE(pvz_id, weekday)'], '#fffaeb', '#fedf89')}
  {svg_box(390, 320, 280, 175, 'operations', ['id PK · op_id UQ', 'pvz_id FK · type in/out/return', 'ts timestamptz · quantity > 0', 'created_by FK users', 'индекс (pvz_id, ts)'], '#eff8ff', '#b2ddff')}
  {svg_box(780, 280, 290, 150, 'costs', ['id PK · pvz_id FK', 'kind fixed / variable', 'amount >= 0', 'period_from / period_to'], '#f4f3ff', '#d9d6fe')}

  {svg_box(30, 480, 250, 150, 'problem_rows', ['id PK', 'correlation_id', 'code: OUT_OF_SCHEDULE / NO_SCHEDULE /', 'UNKNOWN_PVZ / INVALID_TYPE', 'raw_payload · status'], '#fef3f2', '#fecdca')}
  {svg_box(780, 480, 290, 190, 'audit_log', ['id PK · entity / entity_id', 'pvz_id FK · user_id FK', 'action · changed_at', 'old_values / new_values JSON', 'correlation_id'], '#f8fafc', '#cbd5e1')}

  <line x1='280' y1='132' x2='390' y2='132' stroke='#98a2b3' stroke-width='1.4' marker-end='url(#er1)'/>
  <line x1='280' y1='185' x2='390' y2='345' stroke='#98a2b3' stroke-width='1.2' marker-end='url(#er1)'/>
  <line x1='670' y1='150' x2='780' y2='130' stroke='#98a2b3' stroke-width='1.4' marker-end='url(#er1)'/>
  <line x1='530' y1='260' x2='530' y2='320' stroke='#98a2b3' stroke-width='1.4' marker-end='url(#er1)'/>
  <line x1='390' y1='410' x2='280' y2='540' stroke='#98a2b3' stroke-width='1.2' marker-end='url(#er1)'/>
  <line x1='670' y1='410' x2='780' y2='330' stroke='#98a2b3' stroke-width='1.2' marker-end='url(#er1)'/>
  <line x1='670' y1='440' x2='780' y2='560' stroke='#98a2b3' stroke-width='1.2' marker-end='url(#er1)'/>
  <line x1='280' y1='580' x2='780' y2='580' stroke='#e4e7ec' stroke-width='1' stroke-dasharray='4 4'/>
  <text x='300' y='575' font-family='Segoe UI, Arial' font-size='10' fill='#98a2b3'>pvz 1 — N во всех дочерних таблицах</text>
</svg>
"""


def lifecycle_html() -> str:
    steps = [
        ("1", "Клиент", "JSON + JWT"),
        ("2", "Роутер", "роль и scope"),
        ("3", "Use Case", "UC1–UC7"),
        ("4", "Сервис", "расчёт / валидация"),
        ("5", "PostgreSQL", "данные и аудит"),
        ("6", "Ответ", "JSON + correlation_id"),
    ]
    cells = []
    for index, (number, title, subtitle) in enumerate(steps):
        cells.append(
            f"<div class='flow-box'><span>{number}</span><b>{title}</b><small>{subtitle}</small></div>"
        )
        if index < len(steps) - 1:
            cells.append("<div class='flow-arrow'>→</div>")
    return f"<div class='flow'>{''.join(cells)}</div>"


def build() -> None:
    sections: list[str] = []

    sections.append(
        f"""
<section class='cover'>
  <div class='cover-kicker'>Памятка по backend · версия 1.0</div>
  <h1>Система мониторинга<br>почасовой загрузки ПВЗ</h1>
  <p class='cover-lead'>Как устроен backend, откуда берутся цифры и как пройти путь от запуска до отчёта, KPI, карты зон и финансов — с реальными скриншотами.</p>
  <div class='cover-stack'>FastAPI · PostgreSQL · SQLAlchemy · Alembic · JWT · Docker</div>
  <div class='cover-grid'>
    <div><b>7</b><span>сценариев UC1–UC7</span></div>
    <div><b>6</b><span>ролей пользователей</span></div>
    <div><b>7+1</b><span>таблиц: данные + users</span></div>
    <div><b>5958</b><span>операций в seed-наборе</span></div>
    <div><b>42</b><span>автотеста пройдено</span></div>
    <div><b>0</b><span>дублей при повторном seed</span></div>
  </div>
  <div class='cover-note'>Все скриншоты сделаны на работающей системе. Визуализации отчётов, KPI, финансов и карты построены по реальным ответам API; frontend в объём backend-работы не входил.</div>
</section>
"""
    )

    sections.append(
        """
<section class='section'>
  <h1>Содержание</h1>
  <div class='toc'>
    <a>1. Что это за система и зачем она нужна</a>
    <a>2. Архитектура: из чего состоит backend</a>
    <a>3. Данные: 7 таблиц и связи</a>
    <a>4. Роли и разграничение доступа</a>
    <a>5. Запуск с нуля: Docker и локальный вариант</a>
    <a>6. Как пользоваться Swagger</a>
    <a>7. UC1 — регистрация операции и журнал ошибок</a>
    <a>8. UC2 — отчёт «Загрузка ПВЗ»</a>
    <a>9. UC3 — анализ загрузки по региону</a>
    <a>10. UC4 — экспорт CSV</a>
    <a>11. KPI: пять метрик и сравнение T1/T2</a>
    <a>12. UC5 — карта зон и анализ пересечений</a>
    <a>13. UC6 — финансовая эффективность</a>
    <a>14. UC7 — тарифы, затраты и история</a>
    <a>15. Ошибки, correlation_id, аудит и 1С</a>
    <a>16. Тесты, производительность и приёмка</a>
    <a>17. Шпаргалка по эндпойнтам</a>
    <a>18. Если что-то не работает</a>
    <a>19. Мини-сценарий демонстрации на 5 минут</a>
  </div>
  <div class='callout info'><b>Как читать памятку.</b><span>Разделы 1–4 объясняют модель и правила. Разделы 5–6 помогают запустить систему. Разделы 7–14 идут по сценариям UC1–UC7: что делает пользователь, что происходит внутри, какой ответ возвращает API. Раздел 17 можно использовать как шпаргалку.</span></div>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>1. Что это за система</h1>
  <p>ПВЗ — пункт выдачи заказов. У точки есть <b>расписание</b> и <b>паспортная ёмкость</b> <code>capacity_per_hour</code> — сколько операций в час она рассчитана обслуживать. Система собирает операции приёма, выдачи и возврата, считает почасовую нагрузку и показывает, где очередь и перегрузка, а где простой.</p>
  <div class='two-col'>
    <div class='card'>
      <h2>Главная формула</h2>
      <div class='formula'>ops_per_hour = Σ quantity за час<br>load = ops_per_hour / capacity_per_hour<br>перегрузка = load &gt; 1,0</div>
      <p class='muted'>Если за час 12 операций, а ёмкость 10, то load = 1,2 — перегрузка 120%.</p>
    </div>
    <div class='card'>
      <h2>Что получается на выходе</h2>
      <ul class='tight'>
        <li>таблица и тепловая карта «час × день»;</li>
        <li>пять KPI и сравнение T1/T2;</li>
        <li>CSV с шестью фиксированными полями;</li>
        <li>карта зон и пересечения радиусов;</li>
        <li>выручка, затраты, маржа и ROI;</li>
        <li>журнал ошибок и аудит изменений.</li>
      </ul>
    </div>
  </div>
  <h2>Сценарии UC1–UC7</h2>
  {table(['UC', 'Что делает пользователь', 'Что делает backend'], [
    ['UC1', 'Регистрирует операцию in/out/return', 'Проверяет ПВЗ, тип, расписание, время; пишет операцию или проблемную строку'],
    ['UC2', 'Открывает отчёт «Загрузка ПВЗ»', 'Агрегирует операции по часам, считает load, пустые часы и перегрузки'],
    ['UC3', 'Смотрит сводку по региону', 'Сравнивает ПВЗ, строит рейтинг и интервалы перегрузки'],
    ['UC4', 'Нажимает «Экспорт CSV»', 'Отдаёт 6 полей в UTF-8, строки совпадают с отчётом'],
    ['UC5', 'Открывает карту зон', 'Считает пересечения по haversine, кластеры и «невыгодные локации»'],
    ['UC6', 'Открывает финотчёт', 'Считает выручку, затраты, маржу, рентабельность и ROI'],
    ['UC7', 'Меняет тарифы и затраты', 'Валидирует, версионирует и пишет историю в audit_log'],
  ])}
  <h2>Короткий словарь</h2>
  {table(['Термин', 'Значение'], [
    ['ПВЗ', 'Пункт выдачи заказов'],
    ['capacity_per_hour', 'Паспортная ёмкость: сколько операций в час рассчитана точка'],
    ['op_id', 'Идентификатор операции; повтор с тем же op_id не создаёт дубль'],
    ['load', 'Загрузка: отношение числа операций за час к ёмкости'],
    ['Перегрузка', 'Строго load &gt; 1,0'],
    ['Проблемная строка', 'Отклонённая операция с кодом причины в problem_rows'],
    ['T1 / T2', 'Первая и итоговая проверка KPI на одном наборе данных'],
    ['correlation_id', 'Идентификатор запроса для трассировки ошибок и логов'],
  ])}
  {callout('Что система не делает', 'Она не управляет очередью в реальном времени, не хранит посылки и ячейки, не планирует смены и не подключается к реальным API маркетплейсов. Это аналитический MVP на синтетических данных.', 'warn')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>2. Архитектура: из чего состоит backend</h1>
  {architecture_svg()}
  <p>Слои разделены намеренно: роутер отвечает за HTTP и права, use case — за сценарий, сервис — за расчёт, репозиторий/модель — за данные. Расчёт загрузки существует в одном месте, поэтому отчёт, KPI, CSV, 1С и финансы не расходятся между собой.</p>
  <h2>Путь одного запроса</h2>
  {lifecycle_html()}
  <div class='two-col'>
    <div class='card'><h2>Ключевые каталоги</h2>{code('app/api/v1/      — роутеры\\napp/use_cases/   — UC1–UC7\\napp/services/    — load, kpi, geo, finance, csv\\napp/models/      — таблицы SQLAlchemy\\napp/seeds/       — синтетический набор\\nalembic/         — миграции\\ntests/           — unit, integration, perf')}</div>
    <div class='card'><h2>Почему так</h2><ul class='tight'><li>формула load не дублируется;</li><li>права проверяются до бизнес-логики;</li><li>любой UC можно тестировать отдельно;</li><li>ошибки имеют единый формат;</li><li>изменения и выгрузки попадают в аудит.</li></ul></div>
  </div>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>3. Данные: 7 таблиц и связи</h1>
  {er_svg()}
  <p class='muted'>Дополнительно создаётся служебная таблица <code>users</code> — она нужна для JWT и ролей, но не входит в семь предметных таблиц ТЗ.</p>
  {table(['Таблица', 'Зачем нужна', 'Ключевые поля'], [
    ['pvz', 'Справочник точек', 'name, region, capacity_per_hour, lat, lon, radius_m'],
    ['schedule', 'Расписание по дням недели', 'weekday 0..6, open_time, close_time'],
    ['operations', 'Журнал принятых операций', 'op_id UQ, type, ts, quantity'],
    ['problem_rows', 'Отклонённые операции', 'code, raw_payload, status'],
    ['tariffs', 'Версии тарифов', 'valid_from/to, tariff_in/out/return'],
    ['costs', 'Статьи затрат', 'kind fixed/variable, amount, period'],
    ['audit_log', 'История изменений и выгрузок', 'entity, action, old/new values'],
    ['users', 'Пользователи и роли', 'username, password_hash, role, pvz_id, region'],
  ])}
  <div class='two-col'>
    <div class='card'><h2>Ограничения, которые защищают расчёт</h2><ul class='tight'><li><code>quantity &gt; 0</code> и допустимые типы операций;</li><li><code>open_time &lt; close_time</code>, weekday 0..6;</li><li>уникальность <code>op_id</code> и пары «ПВЗ + weekday»;</li><li>тарифы и затраты неотрицательны;</li><li>lat/lon/radius проверяются диапазонами;</li><li>индексы по периоду, ПВЗ, типу и региону.</li></ul></div>
    <div class='card'><h2>Одна операция — одна строка</h2>{code('{\\n  "op_id": "op-2026-11-30-0001",\\n  "pvz_id": 1,\\n  "type": "out",\\n  "ts": "2026-11-30T18:30:00+03:00",\\n  "quantity": 1,\\n  "comment": "Выдача заказа"\\n}')}<p class='muted'>В БД время хранится в UTC, а час и дата для отчёта считаются в часовом поясе <code>Europe/Moscow</code>.</p></div>
  </div>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>4. Роли и разграничение доступа</h1>
  <p>Роль влияет не только на доступные кнопки, но и на то, <b>какие строки вернёт база</b>. Ограничение применяется на каждом эндпойнте: оператор и администратор ПВЗ видят свою точку, супервайзер — свой регион, аналитик и финансы — все ПВЗ.</p>
  {table(['Роль', 'Данные', 'Что может делать'], [
    ['operator', 'свой ПВЗ', 'регистрировать операции, смотреть отчёт и ошибки своей точки'],
    ['pvz_admin', 'свой ПВЗ', 'отчёты, финансы, тарифы и затраты своей точки, аудит своей точки'],
    ['supervisor', 'свой регион', 'отчёты, региональная сводка, финансы региона, просмотр карты и экспорт'],
    ['analyst', 'все ПВЗ', 'все отчёты, KPI, CSV, финансы на чтение, карта и гео-экспорт'],
    ['finance', 'все ПВЗ', 'тарифы, затраты, финансовая отчётность, аудит'],
    ['geoanalyst', 'все ПВЗ', 'геоданные, анализ пересечений, гео-экспорт'],
  ])}
  <div class='two-col'>
    <div class='card'><h2>Аутентификация</h2><ol class='tight'><li><code>POST /auth/login</code> возвращает JWT.</li><li>Токен передаётся в <code>Authorization: Bearer ...</code>.</li><li>Роутер проверяет подпись, срок и <code>token_version</code>.</li><li>При logout версия увеличивается — старые токены перестают работать.</li></ol></div>
    <div class='card'><h2>Коды ответа</h2>{table(['Код', 'Когда'], [['200/201', 'успех'], ['204', 'logout / delete'], ['401', 'нет токена, истёк, отозван'], ['403', 'роль или чужой ПВЗ/регион'], ['404', 'объект не найден'], ['409', 'конфликт периода тарифов'], ['422', 'ошибка данных / валидации']])}</div>
  </div>
  {callout('Проверка прав не в UI', 'Даже если вызвать API напрямую, оператор не получит чужой ПВЗ: backend вернёт 403 или отфильтрует данные. Это проверяется негативными тестами.', 'success')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>5. Запуск с нуля</h1>
  <p>Самый быстрый путь — Docker Compose. Нужен Docker Desktop и свободные порты 8000 и 5432.</p>
  {code('cd backend\\ndocker compose up --build')}
  <p>При старте контейнер <code>api</code> сам применяет миграции Alembic, загружает seed и запускает Uvicorn. Повторный запуск не создаёт дубликаты операций.</p>
  {img('terminal.png', 'Реальный вывод: контейнеры запущены, 42 теста пройдены, миграции на голове')}
  <div class='two-col'>
    <div class='card'><h2>Адреса</h2>{table(['Что', 'Адрес'], [['Swagger', 'http://localhost:8000/docs'], ['Health', 'http://localhost:8000/api/v1/health'], ['API', 'http://localhost:8000/api/v1'], ['PostgreSQL', 'localhost:5432, база pvz']])}</div>
    <div class='card'><h2>Локальный вариант</h2>{code('python -m venv .venv\\n.venv\\\\Scripts\\\\activate\\npip install -r requirements-dev.txt\\nset DATABASE_URL=sqlite:///./pvz_dev.db\\nalembic upgrade head\\npython -m app.seeds.seed\\nuvicorn app.main:app --reload')}</div>
  </div>
  <div class='page-break'></div>
  <h2>Демо-пользователи</h2>
  <p>Пароль у всех — <code>Passw0rd!</code>. Эти пользователи создаются seed-скриптом.</p>
  {table(['Логин', 'Роль', 'Ограничение'], [['operator1', 'operator', 'ПВЗ Москва-1'], ['pvz_admin1', 'pvz_admin', 'ПВЗ Москва-1'], ['supervisor_msk', 'supervisor', 'Москва'], ['supervisor_spb', 'supervisor', 'Санкт-Петербург'], ['analyst', 'analyst', 'все ПВЗ'], ['finance', 'finance', 'все ПВЗ'], ['geoanalyst', 'geoanalyst', 'все ПВЗ']])}
  {callout('Что лежит в seed', '10 ПВЗ в двух регионах, 68 расписаний, 5958 операций за две недели, тарифы и затраты, две точки с неполными геоданными, ошибочные строки, пустые часы и дни без расписания.', 'info')}
  <h2>Быстрая проверка после запуска</h2>
  {table(['Запрос', 'Ожидаемый результат'], [
    ['GET /api/v1/health', '{"status":"ok","version":"1.0.0"}'],
    ['POST /api/v1/auth/login', '200 и access_token'],
    ['GET /api/v1/reports/load', '200 и строки отчёта'],
  ])}
  <p class='muted'>Если health отвечает, а логин возвращает токен — база, миграции и seed готовы. Дальше открывайте Swagger и переходите к сценариям.</p>
  <h2>Остановка и сброс</h2>
  {code("""docker compose down          # остановить, данные сохранить
docker compose down -v       # остановить и удалить БД
docker compose up -d --build  # поднять заново""")}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>6. Как пользоваться Swagger</h1>
  <p>Swagger — это живая документация и одновременно мини-клиент. Через него можно войти, получить токен, выполнить любой запрос и увидеть реальный ответ.</p>
  {img('swagger_top.png', 'Главная страница /docs: все эндпойнты сгруппированы по UC')}
  <ol class='steps'>
    <li><b>Войти.</b> Раскройте <code>POST /auth/login</code>, нажмите Try it out, введите логин и пароль, Execute. Скопируйте <code>access_token</code>.</li>
    <li><b>Авторизоваться.</b> Нажмите кнопку Authorize справа сверху и вставьте токен.</li>
    <li><b>Выбрать эндпойнт.</b> Раскройте нужный блок, нажмите Try it out, заполните параметры или тело.</li>
    <li><b>Выполнить.</b> Нажмите Execute; ниже появится код ответа, JSON и заголовок <code>X-Correlation-ID</code>.</li>
  </ol>
  {img('auth_dialog.png', 'Диалог Authorize: сюда вставляется Bearer-токен')}
  {img('swagger_login_block.png', 'Блок POST /auth/login: схема запроса с логином и паролем')}
  {code("""curl -X POST http://localhost:8000/api/v1/auth/login -H "Content-Type: application/json" -d '{"username":"analyst","password":"Passw0rd!"}'""")}
  {callout('Токен — это ключ', 'Не публикуйте реальные токены. В этой памятке демонстрационные токены отозваны после съёмки экранов.', 'warn')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>7. UC1 — регистрация операции</h1>
  <p>Оператор фиксирует приём, выдачу или возврат. Backend проверяет данные, сохраняет операцию и сразу делает её доступной для расчёта загрузки и выручки.</p>
  {img('swagger_uc1_full.png', 'Реальный запрос и ответ 201: операция сохранена, видны op_id, загрузка и correlation_id')}
  <h2>Что проверяется</h2>
  {table(['№', 'Проверка', 'Код при отказе'], [
    ['1', 'Обязательные поля и формат времени', 'VALIDATION_ERROR'],
    ['2', 'Количество больше нуля', 'VALIDATION_ERROR'],
    ['3', 'ПВЗ существует', 'UNKNOWN_PVZ'],
    ['4', 'Тип in / out / return', 'INVALID_TYPE'],
    ['5', 'На дату есть расписание', 'NO_SCHEDULE'],
    ['6', 'open_time &lt; close_time, weekday 0..6', 'INVALID_SCHEDULE'],
    ['7', 'Время попадает в рабочие часы', 'OUT_OF_SCHEDULE'],
    ['8', 'op_id уникален', 'повтор → 200, DUPLICATE_IGNORED'],
  ])}
  <p>Успешная операция возвращает <code>201</code>, объект операции, <code>correlation_id</code> и сообщение. Отклонённая — <code>422</code>, код причины и запись в журнале проблемных строк.</p>
  <h2>Идемпотентность</h2>
  <p>Если повторить тот же <code>op_id</code>, система не создаст дубль: вернёт <code>200</code>, <code>duplicate: true</code> и существующую операцию. Это защищает импорт от повторной загрузки.</p>
  {img('swagger_uc1_duplicate.png', 'Повторный запрос: duplicate = true, дубль не создан', cls='visual small')}
  {callout('Куда попадают ошибки', 'Отклонённые операции сохраняются в problem_rows с исходными данными, кодом и статусом NEW. Журнал фильтруется по периоду, ПВЗ, коду и статусу.', 'info')}
  {img('swagger_problem_rows_response.png', 'GET /problem-rows: реальные проблемные строки из seed')}
  <h2>Коды проблемных строк</h2>
  {table(['Код', 'Когда возникает', 'Что делать'], [
    ['OUT_OF_SCHEDULE', 'время вне рабочих часов', 'проверить ts и расписание ПВЗ'],
    ['NO_SCHEDULE', 'на дату нет расписания', 'добавить расписание или выбрать рабочий день'],
    ['UNKNOWN_PVZ', 'pvz_id отсутствует', 'исправить справочник или идентификатор'],
    ['INVALID_TYPE', 'тип не in/out/return', 'исправить тип операции'],
  ])}
  <p class='muted'>Журнал фильтруется по периоду, ПВЗ, коду и статусу. Статус NEW → PROCESSED/IGNORED меняется через PATCH.</p>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>8. UC2 — отчёт «Загрузка ПВЗ»</h1>
  <p>Отчёт собирает операции по часам и сравнивает их с ёмкостью. Пустые часы не пропадают: они возвращаются с <code>ops = 0</code> и <code>load = 0</code>. Если на дату нет расписания, отчёт не ломается — в ответе появляется сообщение <code>NO_SCHEDULE</code>; если не задана ёмкость — <code>NO_CAPACITY</code> и <code>load = null</code>.</p>
  {img('demo_report.png', 'Отчёт «Загрузка ПВЗ»: KPI, тепловая карта «час × день» и таблица за день — данные из реального API')}
  <div class='two-col'>
    <div class='card'><h2>Фильтры</h2><ul class='tight'><li>период <code>date_from</code> / <code>date_to</code>;</li><li>ПВЗ <code>pvz_id</code>;</li><li>регион <code>region</code>;</li><li>тип операции <code>op_type</code>;</li><li>сортировка и пагинация.</li></ul></div>
    <div class='card'><h2>Что вернётся</h2><ul class='tight'><li>строки <code>pvz_id, date, hour, ops, capacity, load, overload, status</code>;</li><li>итоги по всей выборке;</li><li>сообщения по дням без расписания;</li><li>отдельный heatmap-эндпойнт.</li></ul></div>
  </div>
  {img('swagger_uc2_response.png', 'Сырой JSON ответа GET /reports/load: строки, load и статусы')}
  {callout('Проверка формулы', 'На скриншоте за 18:00 24 ноября: ops = 8, capacity = 12, load = 0,6667 → 66,7%. Это ровно ops / capacity.', 'success')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>9. UC3 — анализ загрузки по региону</h1>
  <p>Супервайзер видит не одну точку, а весь регион: кто перегружен, у кого простой, в какие интервалы нагрузка выше. Backend сам ограничивает выборку регионом роли.</p>
  {img('demo_region.png', 'Региональная сводка: рейтинг ПВЗ, средняя загрузка, пик и интервалы перегрузки')}
  <div class='two-col'>
    <div class='card'><h2>Как читать</h2><ul class='tight'><li><b>Место</b> — рейтинг по средней загрузке;</li><li><b>Пик</b> — максимальная загрузка за период;</li><li><b>Часы перегрузки</b> — сколько часов load &gt; 1;</li><li><b>Интервалы</b> — сколько непрерывных периодов перегрузки.</li></ul></div>
    <div class='card'><h2>Ограничение доступа</h2><p>Супервайзер Москвы не может запросить Санкт-Петербург: <code>403</code>. Аналитик и финансовый контролёр видят все регионы.</p><p class='muted'>Для ПВЗ без расписания возвращается пометка «нет данных», остальные точки считаются.</p></div>
  </div>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>10. UC4 — экспорт CSV</h1>
  <p>CSV нужен для проверки KPI, обмена с 1С и внешней аналитики. Формат фиксирован: шесть полей, UTF-8, заголовок, разделитель <code>,</code>.</p>
  {code('pvz_id,date,hour,ops,capacity,load\\n1,2026-11-24,9,1,12,0.0833\\n1,2026-11-24,10,1,12,0.0833\\n1,2026-11-24,11,3,12,0.25')}
  <div class='two-col'>
    <div class='card'><h2>Правила</h2><ul class='tight'><li>кодировка UTF-8;</li><li>шесть полей и корректные заголовки;</li><li>строки совпадают с отчётом;</li><li>пустая выборка — только заголовок;</li><li>экспорт пишется в audit_log.</li></ul></div>
    <div class='card'><h2>Запрос</h2>{code('GET /api/v1/reports/load/export\\n  ?date_from=2026-11-24\\n  &date_to=2026-11-30\\n  &pvz_id=1')}<p class='muted'>Ответ: <code>text/csv; charset=utf-8</code>.</p></div>
  </div>
  {callout('Почему совпадает с отчётом', 'CSV и JSON-отчёт строятся из одного и того же набора строк Load Calculator. Поэтому расхождений «в отчёте 8, в CSV 7» быть не может.', 'success')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>11. KPI: пять метрик</h1>
  <p>KPI считается по тем же строкам загрузки, что и отчёт. Поэтому его можно использовать для сравнения T1 и T2 на одном наборе данных.</p>
  {table(['Метрика', 'Формула / смысл', 'Цель'], [
    ['Доля часов с перегрузкой', 'часы с load &gt; 1 / все рабочие часы × 100%', '≤ 10%'],
    ['Средняя загрузка в часы пик', 'среднее load в пиковые часы × 100%', '70–90%'],
    ['Доля часов с низкой загрузкой', 'часы с load &lt; 30% / все рабочие часы × 100%', '≤ 20%'],
    ['Точность расчёта', 'часы, где load = ops / capacity, / проверенные часы', '100% на тестовых данных'],
    ['Правильность отчёта/CSV', 'строки с шестью полями и совпадением с отчётом / все строки', '100%'],
  ])}
  {img('swagger_kpi_response.png', 'Ответ GET /kpi: пять метрик, цели и признаки compliance')}
  <div class='two-col'>
    <div class='card'><h2>Пиковые часы</h2><p>По умолчанию 18, 19, 20. Меняются переменной <code>PEAK_HOURS</code> или параметром <code>peak_hours=18,19,20</code>.</p></div>
    <div class='card'><h2>Сравнение T1/T2</h2>{code('GET /api/v1/kpi/compare\\n  ?period1_from=...&period1_to=...\\n  &period2_from=...&period2_to=...')}<p class='muted'>Возвращает метрики двух периодов и дельту по каждой.</p></div>
  </div>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>12. UC5 — карта зон и анализ пересечений</h1>
  <p>У каждого ПВЗ есть координаты и радиус обслуживания. Система показывает точки и окружности, попарно считает пересечения и находит кластеры, где зоны мешают друг другу.</p>
  {img('demo_zones.png', 'Карта зон, пересечения, кластеры и рекомендации — реальные данные API')}
  <h2>Как считается пересечение</h2>
  <ol class='steps'>
    <li><b>Расстояние.</b> Между центрами — по формуле haversine (метры).</li>
    <li><b>Площадь.</b> Если окружности пересекаются, считается площадь линзы; если одна внутри другой — площадь меньшей.</li>
    <li><b>Доля.</b> Площадь пересечения / площадь меньшей зоны.</li>
    <li><b>Порог.</b> По умолчанию 30%; пары ниже порога не образуют кластер.</li>
    <li><b>Кластеры.</b> Компоненты связности графа значимых пересечений.</li>
    <li><b>Флаг.</b> Если зона пересекается с K и более зонами (K = 3), она помечается «невыгодной» и получает рекомендацию.</li>
  </ol>
  {callout('Неполные геоданные', 'Если нет lat, lon или radius_m, точка помечается geo_complete = false и исключается из анализа пересечений. В ответе она остаётся отдельным списком incomplete.', 'warn')}
  {table(['Эндпойнт', 'Кто имеет доступ', 'Что делает'], [
    ['GET /pvz/zones', 'supervisor, analyst, geoanalyst', 'точки, радиусы, признак полноты'],
    ['POST /pvz/zones/analyze', 'geoanalyst', 'пересечения, кластеры, флаг'],
    ['GET /pvz/zones/export', 'supervisor, analyst, geoanalyst', 'CSV или JSON'],
    ['PATCH /pvz/zones/{id}/geo', 'geoanalyst', 'редактирование координат и радиуса'],
  ])}
  {callout('Пример из демо', 'ПВЗ Москва-1 и Москва-2: расстояние 358 м, доля пересечения 93% от меньшей зоны. Порог 30% пройден, пара входит в кластер. У ПВЗ Москва-1 три соседа — при K = 3 он помечен как «невыгодная локация».', 'success')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>13. UC6 — финансовая эффективность</h1>
  <p>Финансовый модуль отвечает на вопрос: точка зарабатывает или съедает деньги. Он использует операции за период и действующие тарифы, а также постоянные и переменные статьи затрат.</p>
  {img('demo_finance.png', 'Финансовый отчёт: выручка, затраты, маржа, рентабельность, ROI и убыточные точки')}
  <div class='card'><h2>Формулы</h2><div class='formula'>revenue = Σ (quantity × tariff_type)<br>costs = fixed + variable × total_ops<br>margin = revenue − costs<br>profitability = margin / revenue<br>ROI = (revenue − costs) / costs<br>убыточная точка = margin &lt; 0</div></div>
  <div class='two-col'>
    <div class='card'><h2>Особые случаи</h2><ul class='tight'><li>нет тарифов → <code>TARIFFS_MISSING</code>, выручка не считается;</li><li>нет затрат → <code>COSTS_INCOMPLETE</code>, расчёт неполный;</li><li>нет операций → выручка 0, постоянные затраты дают убыток;</li><li>постоянные затраты распределяются по дням периода статьи.</li></ul></div>
    <div class='card'><h2>Запрос</h2>{code('GET /api/v1/finance/efficiency\\n  ?date_from=2026-11-24\\n  &date_to=2026-11-30\\n  &region=Москва')}<p class='muted'>Фильтры: период, ПВЗ, регион. 100+ ПВЗ — не более 3 секунд по ТЗ.</p></div>
  </div>
  <h2>Пример расчёта: ПВЗ Москва-1</h2>
  {table(['Показатель', 'Значение'], [
    ['Операции за период', '348'],
    ['Выручка', '5 428 ₽'],
    ['Затраты (fixed + variable)', '5 002 ₽'],
    ['Маржа', '427 ₽'],
    ['Рентабельность', '7,9%'],
    ['ROI', '8,5%'],
  ])}
  <p class='muted'>Значения взяты из реального ответа API на скриншоте выше; клиент не пересчитывает финансы самостоятельно.</p>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>14. UC7 — тарифы, затраты и история</h1>
  <p>Тарифы версионируются по периоду. Новая версия автоматически закрывает предыдущую за день до начала, а каждое изменение фиксируется в audit_log: кто, когда, что и на что изменил.</p>
  {img('demo_tariffs.png', 'Версии тарифов и статьи затрат ПВЗ Москва-1')}
  <div class='two-col'>
    <div class='card'><h2>Тарифы</h2><ul class='tight'><li>ставки in / out / return;</li><li><code>valid_from</code> / <code>valid_to</code>;</li><li>нельзя отрицательные значения;</li><li>пересечение периодов → <code>409</code>;</li><li>история: <code>GET /tariffs/{id}/history</code>.</li></ul></div>
    <div class='card'><h2>Затраты</h2><ul class='tight'><li><code>fixed</code> — сумма за период, распределяется по дням;</li><li><code>variable</code> — ставка за операцию;</li><li>CRUD + аудит изменений;</li><li>просмотр аудита — finance и pvz_admin (свой ПВЗ).</li></ul></div>
  </div>
  {callout('История — это не только тарифы', 'audit_log хранит изменения тарифов, затрат, операций, геоданных и факты выгрузок CSV/1С. Ошибки и отклонённые операции живут отдельно — в problem_rows.', 'info')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>15. Ошибки, correlation_id, аудит и 1С</h1>
  <h2>Единый формат ошибки</h2>
  {code('{\\n  "error": {\\n    "code": "OUT_OF_SCHEDULE",\\n    "message": "Операция вне рабочих часов",\\n    "details": {"problem_row_id": 12},\\n    "correlation_id": "6f3f0c2e-..."\\n  }\\n}')}
  <p><code>correlation_id</code> можно передать в <code>X-Correlation-ID</code>; сервер вернёт его в заголовке и сохранит в журнале ошибок и аудите. По нему удобно искать причину инцидента.</p>
  <div class='two-col'>
    <div class='card'><h2>Аудит</h2><ul class='tight'><li>кто и когда изменил тариф, затраты, операцию, геоданные;</li><li>выгрузки CSV и 1С;</li><li>просмотр: finance — все, pvz_admin — свой ПВЗ;</li><li><code>GET /audit-log</code> с фильтрами.</li></ul></div>
    <div class='card'><h2>1С</h2><ul class='tight'><li><code>GET /integration/1c/operations</code> — операции JSON/CSV;</li><li><code>GET /integration/1c/load</code> — агрегаты загрузки;</li><li>стабильные поля и UTF-8;</li><li>идемпотентность повторной загрузки по <code>op_id</code>.</li></ul></div>
  </div>
  <h2>Контракт выгрузки для 1С</h2>
  {table(['Файл', 'Заголовок'], [
    ['operations.csv', 'op_id,pvz_id,pvz_name,region,type,ts,quantity,comment'],
    ['load.csv', 'pvz_id,date,hour,ops,capacity,load,overload,status'],
    ['load report (UC4)', 'pvz_id,date,hour,ops,capacity,load'],
  ])}
  {callout('Авторизация 1С', 'Можно использовать JWT пользователя с правом чтения или сервисный заголовок X-Integration-Key, если задан INTEGRATION_API_KEY.', 'info')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>16. Тесты, производительность и приёмка</h1>
  {img('terminal.png', 'Реальный прогон: 42 теста, миграции на голове, контейнеры запущены')}
  <div class='two-col'>
    <div class='card'><h2>Что покрыто</h2><ul class='tight'><li>6+ валидаций UC1 и все коды ошибок;</li><li>идемпотентность op_id и problem_rows;</li><li>пустые часы, NO_SCHEDULE, NO_CAPACITY;</li><li>фильтры отчёта, CSV, регион;</li><li>5 KPI и сравнение T1/T2;</li><li>роли, 401/403, чужой ПВЗ/регион;</li><li>тарифы, затраты, аудит;</li><li>гео, пересечения, неполные данные;</li><li>выгрузки 1С и производительность.</li></ul></div>
    <div class='card'><h2>Цели производительности</h2>{table(['Операция', 'Цель'], [['Отчёт 200+ операций', '≤ 2 с'], ['Финансы 100+ ПВЗ', '≤ 3 с'], ['Анализ 100+ ПВЗ', '≤ 5 с'], ['Карта зон', '≤ 2 с']])}<p class='muted'>Проверяется тестами с маркером <code>perf</code>.</p></div>
  </div>
  <h2>Критерии приёмки backend</h2>
  {table(['Критерий', 'Статус'], [
    ['7 таблиц + users, миграции на чистой БД', 'выполнено'],
    ['seed ≥ 200 операций и геоданные', 'выполнено: 5958 операций'],
    ['6+ валидаций, идемпотентность, журнал', 'выполнено'],
    ['load, перегрузка, пустые часы, 5 KPI', 'выполнено'],
    ['отчёт, фильтры, heatmap, регион', 'выполнено'],
    ['CSV: 6 полей, UTF-8, совпадение', 'выполнено'],
    ['финансы, тарифы, история, ROI', 'выполнено'],
    ['6 ролей, 401/403, data scope', 'выполнено'],
    ['гео: зоны, пересечения, кластеры, экспорт', 'выполнено'],
    ['производительность и тесты', '42 теста пройдено'],
  ])}
  {code('cd backend\\npytest              # все тесты\\npytest -m perf      # только производительность\\npytest --cov=app    # покрытие')}
  {callout('Тесты не требуют PostgreSQL', 'Интеграционные тесты поднимают SQLite in-memory и переопределяют зависимость БД. Поэтому pytest можно запускать без Docker; PostgreSQL отдельно проверяется через docker compose.', 'info')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>17. Шпаргалка по эндпойнтам</h1>
  {table(['UC', 'Метод и путь', 'Роли', 'Назначение'], [
    ['Auth', 'POST /auth/login', 'все', 'получить JWT'],
    ['Auth', 'POST /auth/logout', 'авторизованные', 'отозвать токены'],
    ['Auth', 'GET /auth/me', 'авторизованные', 'текущий пользователь'],
    ['UC1', 'POST /operations', 'operator, pvz_admin', 'зарегистрировать операцию'],
    ['UC1', 'GET /operations', 'operator…finance', 'журнал операций'],
    ['UC1', 'GET /problem-rows', 'operator…finance', 'журнал ошибок'],
    ['UC1', 'PATCH /problem-rows/{id}', 'analyst, finance, pvz_admin', 'статус обработки'],
    ['UC2', 'GET /reports/load', 'operator…finance', 'отчёт и итоги'],
    ['UC2', 'GET /reports/load/heatmap', 'operator…finance', 'час × день'],
    ['UC3', 'GET /reports/region/summary', 'supervisor, analyst, finance', 'сводка региона'],
    ['UC4', 'GET /reports/load/export', 'pvz_admin…finance', 'CSV'],
    ['KPI', 'GET /kpi', 'operator…finance', '5 метрик'],
    ['KPI', 'GET /kpi/compare', 'supervisor, analyst, finance', 'T1/T2'],
    ['UC5', 'GET /pvz/zones', 'supervisor, analyst, geoanalyst', 'зоны'],
    ['UC5', 'POST /pvz/zones/analyze', 'geoanalyst', 'пересечения и кластеры'],
    ['UC5', 'GET /pvz/zones/export', 'supervisor, analyst, geoanalyst', 'CSV/JSON'],
    ['UC5', 'PATCH /pvz/zones/{id}/geo', 'geoanalyst', 'геоданные'],
    ['UC6', 'GET /finance/efficiency', 'pvz_admin…finance', 'выручка, маржа, ROI'],
    ['UC7', 'GET/POST /pvz/{id}/tariffs', 'pvz_admin, finance', 'тарифы'],
    ['UC7', 'GET /tariffs/{id}/history', 'pvz_admin, finance', 'история'],
    ['UC7', 'GET/POST /pvz/{id}/costs', 'pvz_admin, finance', 'затраты'],
    ['UC7', 'PATCH/DELETE /costs/{id}', 'pvz_admin, finance', 'изменение/удаление'],
    ['Audit', 'GET /audit-log', 'finance, pvz_admin', 'аудит'],
    ['1С', 'GET /integration/1c/operations', 'JWT/API-key', 'операции'],
    ['1С', 'GET /integration/1c/load', 'JWT/API-key', 'агрегаты'],
  ], cls='compact')}
  <p class='muted'>Полный контракт: <code>backend/docs/api-contract.md</code>. Swagger: <code>http://localhost:8000/docs</code>.</p>
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>18. Если что-то не работает</h1>
  {table(['Симптом', 'Причина и решение'], [
    ['401 Unauthorized', 'Нет токена, истёк срок или был logout. Получите новый токен через /auth/login; старый отозван.'],
    ['403 Forbidden', 'Роль не имеет права или запрошен чужой ПВЗ/регион. Проверьте пользователя и scope.'],
    ['NO_SCHEDULE', 'На выбранную дату у ПВЗ нет расписания. Это не ошибка сервера: добавьте расписание или выберите рабочий день.'],
    ['Пустой отчёт', 'Нет операций за период или фильтр слишком узкий. Проверьте даты, ПВЗ, регион и тип.'],
    ['NO_CAPACITY', 'У ПВЗ не задана capacity_per_hour. Заполните ёмкость — load начнёт считаться.'],
    ['TARIFFS_MISSING', 'На период нет действующего тарифа. Создайте версию тарифа в UC7.'],
    ['Не стартует Docker', 'Порты 8000/5432 заняты или Docker не запущен. Освободите порты, выполните docker compose ps и docker compose logs api.'],
    ['Нет данных после перезапуска', 'Если удаляли volume, выполните миграции и seed: alembic upgrade head && python -m app.seeds.seed.'],
    ['Повторный seed', 'Он идемпотентен: существующие op_id не дублируются.'],
  ])}
  {code('docker compose logs api --tail=100\\ndocker compose exec api alembic current\\ndocker compose exec api python -m app.seeds.seed')}
  {callout('Сбросить демо-данные', 'docker compose down -v && docker compose up --build. Команда удаляет volume PostgreSQL и заново применяет миграции и seed.', 'warn')}
</section>
"""
    )

    sections.append(
        f"""
<section class='section'>
  <h1>19. Мини-сценарий демонстрации на 5 минут</h1>
  <ol class='steps'>
    <li><b>Запуск.</b> <code>docker compose up --build</code>, открыть <code>/docs</code>, показать здоровье <code>/health</code>.</li>
    <li><b>Оператор.</b> Войти как <code>operator1</code>, зарегистрировать операцию, повторить — показать <code>duplicate: true</code>. Отправить операцию вне расписания — показать <code>OUT_OF_SCHEDULE</code> и журнал.</li>
    <li><b>Аналитик.</b> Открыть отчёт, heatmap, KPI, выгрузить CSV. Показать, что строка CSV совпадает с отчётом.</li>
    <li><b>Супервайзер.</b> Открыть сводку Москвы: рейтинг ПВЗ и интервалы перегрузки.</li>
    <li><b>Геоаналитик.</b> Открыть карту зон, запустить анализ с порогом 30% и K=3, показать кластер и флаг «невыгодная локация», выгрузить гео-отчёт.</li>
    <li><b>Финансы.</b> Открыть финанализ, показать убыточные точки, изменить тариф, открыть историю и аудит.</li>
    <li><b>Финал.</b> Показать <code>pytest</code>: 42 теста, включая производительность.</li>
  </ol>
  <div class='closing'>
    <h2>Главная мысль</h2>
    <p>Все цифры в системе рождаются из одного проверенного журнала операций и одного расчётного сервиса загрузки. Поэтому отчёт, KPI, CSV, 1С, финансы и карта зон согласованы между собой, а любую ошибку можно проследить по <code>correlation_id</code>.</p>
  </div>
  <p class='muted center'>Памятка подготовлена по реализованному backend v1.0 · декабрь 2026</p>
</section>
"""
    )

    document = f"""<!doctype html>
<html lang='ru'>
<head>
<meta charset='utf-8'>
<title>ПВЗ — памятка по backend</title>
<style>
@page {{ size: A4; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.48; color: #1d2939; background: #fff; }}
h1 {{ font-size: 24pt; line-height: 1.12; margin: 0 0 8mm; color: #101828; letter-spacing: -.4px; }}
h2 {{ font-size: 14pt; margin: 6mm 0 2.5mm; color: #101828; }}
p {{ margin: 0 0 3.2mm; }}
ul, ol {{ margin: 0 0 3.5mm 5mm; padding: 0; }}
li {{ margin-bottom: 1.4mm; }}
code {{ font-family: Consolas, 'Cascadia Mono', monospace; font-size: 8.8pt; background: #f2f4f7; color: #344054; padding: .4mm 1.4mm; border-radius: 1.5mm; }}
pre.code {{ background: #0b1220; color: #d7e2f0; padding: 4mm 5mm; border-radius: 3mm; font-family: Consolas, monospace; font-size: 8.2pt; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; page-break-inside: avoid; }}
pre.code code {{ background: none; color: inherit; padding: 0; font-size: inherit; }}
.section {{ page-break-before: always; }}
.cover {{ page-break-after: always; background: linear-gradient(145deg, #071a35 0%, #0b3b66 55%, #0e7490 100%); color: #fff; border-radius: 7mm; padding: 18mm 15mm 12mm; min-height: 250mm; position: relative; overflow: hidden; }}
.cover:before {{ content: ''; position: absolute; width: 110mm; height: 110mm; border-radius: 50%; right: -30mm; top: -30mm; background: rgba(56,189,248,.18); }}
.cover:after {{ content: ''; position: absolute; width: 70mm; height: 70mm; border-radius: 50%; left: -20mm; bottom: 20mm; background: rgba(45,212,191,.16); }}
.cover-kicker {{ font-size: 9pt; text-transform: uppercase; letter-spacing: 2.2px; color: #a5f3fc; font-weight: 700; }}
.cover h1 {{ color: #fff; font-size: 34pt; margin: 10mm 0 6mm; }}
.cover-lead {{ color: #dbeafe; font-size: 13pt; line-height: 1.55; max-width: 150mm; margin-bottom: 10mm; }}
.cover-stack {{ display: inline-block; background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22); padding: 3mm 5mm; border-radius: 99px; font-size: 9pt; letter-spacing: .4px; margin-bottom: 16mm; }}
.cover-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; position: relative; z-index: 2; }}
.cover-grid div {{ background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.18); border-radius: 3mm; padding: 4mm; }}
.cover-grid b {{ display: block; font-size: 22pt; color: #fff; }}
.cover-grid span {{ display: block; font-size: 8.5pt; color: #c7e6f5; margin-top: 1mm; }}
.cover-note {{ position: absolute; bottom: 12mm; left: 15mm; right: 15mm; font-size: 8.4pt; color: #bae6fd; border-top: 1px solid rgba(255,255,255,.2); padding-top: 3mm; }}
.toc {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2mm 3mm; }}
.toc a {{ display: block; padding: 1.9mm 3mm; background: #f8fafc; border: 1px solid #e4e7ec; border-radius: 2mm; color: #344054; font-size: 10.2pt; }}
.card {{ background: #f8fafc; border: 1px solid #e4e7ec; border-radius: 3.5mm; padding: 4.5mm; margin-bottom: 4mm; page-break-inside: avoid; }}
.card h2 {{ margin-top: 0; font-size: 12.5pt; }}
.two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; }}
.callout {{ border-radius: 3mm; padding: 3.5mm 4.5mm; margin: 4mm 0; font-size: 9.4pt; page-break-inside: avoid; }}
.callout b {{ display: block; margin-bottom: 1.2mm; }}
.callout.info {{ background: #eff8ff; border-left: 4px solid #2e90fa; }}
.callout.success {{ background: #ecfdf3; border-left: 4px solid #12b76a; }}
.callout.warn {{ background: #fffaeb; border-left: 4px solid #f79009; }}
table {{ width: 100%; border-collapse: collapse; margin: 3mm 0 5mm; font-size: 8.9pt; page-break-inside: auto; }}
th {{ background: #f2f4f7; text-align: left; padding: 2mm 2.2mm; color: #475467; font-size: 7.8pt; text-transform: uppercase; letter-spacing: .35px; border-bottom: 1px solid #d0d5dd; }}
td {{ padding: 2mm 2.2mm; border-bottom: 1px solid #eaecf0; vertical-align: top; }}
tr:nth-child(even) td {{ background: #fcfcfd; }}
table.compact {{ font-size: 8.2pt; }}
table.compact td, table.compact th {{ padding: 1.5mm 1.8mm; }}
.visual {{ margin: 4mm 0 5mm; page-break-inside: avoid; text-align: center; }}
.visual img {{ max-width: 100%; max-height: 195mm; width: auto; border: 1px solid #e4e7ec; border-radius: 2.5mm; box-shadow: 0 2mm 6mm rgba(16,24,40,.08); }}
.visual figcaption {{ font-size: 8pt; color: #667085; margin-top: 2mm; }}
.visual.small img {{ max-height: 55mm; }}
.page-break {{ page-break-before: always; }}
.diagram {{ width: 100%; height: auto; border: 1px solid #e4e7ec; border-radius: 3mm; margin: 4mm 0 5mm; background: #fff; }}
.flow {{ display: flex; align-items: stretch; gap: 1.5mm; margin: 4mm 0 6mm; page-break-inside: avoid; }}
.flow-box {{ flex: 1; background: #f8fafc; border: 1px solid #e4e7ec; border-radius: 2.5mm; padding: 2.6mm; text-align: center; }}
.flow-box span {{ display: block; width: 5mm; height: 5mm; line-height: 5mm; margin: 0 auto 1.5mm; border-radius: 50%; background: #175cd3; color: #fff; font-size: 7pt; font-weight: 700; }}
.flow-box b {{ display: block; font-size: 8.8pt; }}
.flow-box small {{ display: block; color: #667085; font-size: 7.2pt; margin-top: .8mm; }}
.flow-arrow {{ display: flex; align-items: center; color: #98a2b3; font-size: 13pt; }}
.formula {{ background: #0b1220; color: #d7e2f0; padding: 4mm 5mm; border-radius: 3mm; font-family: Consolas, monospace; font-size: 9pt; line-height: 1.8; margin: 3mm 0; }}
.steps li {{ margin-bottom: 2.2mm; }}
.tight li {{ margin-bottom: 1mm; }}
.muted {{ color: #667085; font-size: 8.8pt; }}
.center {{ text-align: center; }}
.closing {{ background: linear-gradient(135deg, #eff8ff, #ecfdf3); border: 1px solid #b2ddff; border-radius: 4mm; padding: 6mm; margin-top: 8mm; }}
.closing h2 {{ margin-top: 0; }}
</style>
</head>
<body>
{''.join(sections)}
</body>
</html>"""

    html_path = HERE / "memo.html"
    html_path.write_text(document, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 1000})
        page.goto(html_path.as_uri(), wait_until="networkidle")
        page.emulate_media(media="print")
        page.pdf(
            path=str(HERE / "ПВЗ_Backend_Памятка_v1.0.pdf"),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=(
                "<div style='font-family:Segoe UI,Arial;font-size:7px;color:#98a2b3;width:100%;padding:0 14mm;display:flex;justify-content:space-between;'>"
                "<span>ПВЗ · мониторинг почасовой загрузки</span><span>backend v1.0</span></div>"
            ),
            footer_template=(
                "<div style='font-family:Segoe UI,Arial;font-size:7px;color:#98a2b3;width:100%;text-align:center;'>"
                "стр. <span class='pageNumber'></span> из <span class='totalPages'></span></div>"
            ),
            margin={"top": "18mm", "bottom": "15mm", "left": "13mm", "right": "13mm"},
        )
        browser.close()

    print("PDF:", HERE / "ПВЗ_Backend_Памятка_v1.0.pdf")


if __name__ == "__main__":
    build()
