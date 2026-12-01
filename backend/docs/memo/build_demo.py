from __future__ import annotations

import html
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8000"
OUT = Path(__file__).parent / "assets"
DATE_FROM = "2026-11-24"
DATE_TO = "2026-11-30"


def login(username: str) -> str:
    data = json.dumps({"username": username, "password": "Passw0rd!"}).encode()
    request = urllib.request.Request(
        BASE + "/api/v1/auth/login",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())["access_token"]


def api(path: str, token: str, params: dict | None = None) -> dict:
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def api_post(path: str, token: str, body: dict) -> dict:
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else "—"))


def load_color(load: float | None) -> str:
    if load is None:
        return "#e5e7eb"
    if load > 1:
        return "#d92d20"
    if load >= 0.7:
        return "#f79009"
    if load >= 0.3:
        return "#fdb022"
    return "#32d583"


def kpi_name(name: str) -> str:
    return {
        "overload_share": "Доля часов с перегрузкой",
        "avg_peak_load": "Средняя загрузка в пики",
        "low_load_share": "Доля часов с низкой загрузкой",
        "calculation_accuracy": "Точность расчёта",
        "report_csv_correctness": "Правильность отчёта/CSV",
    }.get(name, name)


def map_svg(zones: list[dict], pairs: list[dict], unprofitable: set[int], region: str) -> str:
    region_zones = [z for z in zones if z["region"] == region and z["geo_complete"]]
    if not region_zones:
        return "<div class='empty'>Нет полных геоданных</div>"
    mean_lat = sum(z["lat"] for z in region_zones) / len(region_zones)
    cos_lat = max(0.1, math.cos(math.radians(mean_lat)))
    points = []
    for zone in region_zones:
        x = zone["lon"] * 111_320 * cos_lat
        y = -zone["lat"] * 111_320
        points.append((zone, x, y, zone["radius_m"]))
    min_x = min(x - r for _, x, _, r in points)
    max_x = max(x + r for _, x, _, r in points)
    min_y = min(y - r for _, _, y, r in points)
    max_y = max(y + r for _, _, y, r in points)
    width, height, padding = 560, 380, 50
    scale = min((width - 2 * padding) / max(1, max_x - min_x), (height - 2 * padding) / max(1, max_y - min_y))
    def px(x: float) -> float:
        return padding + (x - min_x) * scale
    def py(y: float) -> float:
        return padding + (y - min_y) * scale

    parts = [
        f"<svg viewBox='0 0 {width} {height}' xmlns='http://www.w3.org/2000/svg' class='zone-map'>",
        "<defs><pattern id='grid' width='24' height='24' patternUnits='userSpaceOnUse'>"
        "<path d='M 24 0 L 0 0 0 24' fill='none' stroke='#e8edf3' stroke-width='1'/></pattern></defs>",
        f"<rect width='{width}' height='{height}' fill='url(#grid)' rx='14'/>",
    ]
    zone_by_id = {z["pvz_id"]: z for z in region_zones}
    for pair in pairs:
        if not pair["above_threshold"] or pair["pvz_a"] not in zone_by_id or pair["pvz_b"] not in zone_by_id:
            continue
        a = next(p for p in points if p[0]["pvz_id"] == pair["pvz_a"])
        b = next(p for p in points if p[0]["pvz_id"] == pair["pvz_b"])
        parts.append(
            f"<line x1='{px(a[1]):.1f}' y1='{py(a[2]):.1f}' x2='{px(b[1]):.1f}' y2='{py(b[2]):.1f}' "
            "stroke='#7c3aed' stroke-width='2' stroke-dasharray='6 5' opacity='0.75'/>"
        )
    for zone, x, y, radius in points:
        color = "#d92d20" if zone["pvz_id"] in unprofitable else ("#7c3aed" if region_zones else "#2563eb")
        parts.append(
            f"<circle cx='{px(x):.1f}' cy='{py(y):.1f}' r='{max(6, radius * scale):.1f}' "
            f"fill='{color}' fill-opacity='0.12' stroke='{color}' stroke-width='2.5'/>"
        )
        parts.append(
            f"<circle cx='{px(x):.1f}' cy='{py(y):.1f}' r='4' fill='{color}'/>"
        )
        parts.append(
            f"<text x='{px(x):.1f}' y='{py(y) - 8:.1f}' text-anchor='middle' "
            "font-family='Segoe UI, Arial' font-size='12' font-weight='700' fill='#101828'>"
            f"ПВЗ {zone['pvz_id']}</text>"
        )
    parts.append("</svg>")
    return "".join(parts)


def page_report(report: dict, kpi: dict) -> str:
    items = report["items"]
    pvz_id = 1
    dates = sorted({item["date"] for item in items if item["pvz_id"] == pvz_id})
    hours = sorted({item["hour"] for item in items if item["pvz_id"] == pvz_id and item["hour"] is not None})
    lookup = {(item["date"], item["hour"]): item for item in items if item["pvz_id"] == pvz_id}
    heat_rows = []
    for day in dates:
        cells = [
            f"<div class='hcell' style='background:{load_color((lookup.get((day, hour)) or {}).get('load'))}' "
            f"title='{day} {hour}:00 — ops={((lookup.get((day, hour)) or {}).get('ops', 0))}'>"
            f"{(((lookup.get((day, hour)) or {}).get('load')) or 0) * 100:.0f}%</div>"
            for hour in hours
        ]
        heat_rows.append(
            f"<div class='heat-row'><div class='heat-day'>{day[5:]}</div>{''.join(cells)}</div>"
        )
    heat_header = "".join(f"<div class='heat-hour'>{hour:02d}</div>" for hour in hours)
    kpi_cards = "".join(
        f"<div class='kpi-card'><div class='kpi-name'>{kpi_name(metric['name'])}</div>"
        f"<div class='kpi-value'>{esc(metric['value'])}{esc(metric['unit'])}</div>"
        f"<div class='kpi-target {'ok' if metric.get('compliant') else 'bad'}'>"
        f"{'в норме' if metric.get('compliant') else 'вне цели'} · {esc(metric['target'])}</div></div>"
        for metric in kpi["metrics"]
    )
    day_rows = sorted(
        [item for item in items if item["pvz_id"] == pvz_id and item["date"] == dates[0]],
        key=lambda item: item["hour"],
    )
    table_rows = "".join(
        f"<tr class='{'over' if row['overload'] else ''}'><td>{row['date']}</td><td>{row['hour']:02d}:00</td>"
        f"<td>{row['ops']}</td><td>{row['capacity']:.0f}</td><td>{row['load'] * 100:.1f}%</td>"
        f"<td>{'да' if row['overload'] else 'нет'}</td><td>{row['status']}</td></tr>"
        for row in day_rows
    )
    totals = report["totals"]
    return f"""
<section class='page' id='report'>
  <div class='doc-head'>
    <div class='badge'>Демонстрационные данные из реального API</div>
    <h1>UC2. Отчёт «Загрузка ПВЗ»</h1>
    <p>ПВЗ Москва-1 · {DATE_FROM} — {DATE_TO} · источники: <code>GET /reports/load</code>, <code>GET /kpi</code></p>
  </div>
  <div class='summary-line'>
    <span>Всего операций: <b>{totals['total_ops']}</b></span>
    <span>Рабочих часов: <b>{totals['working_hours']}</b></span>
    <span>Средняя загрузка: <b>{(totals['avg_load'] or 0) * 100:.1f}%</b></span>
    <span>Часов перегрузки: <b>{totals['overload_hours']}</b></span>
  </div>
  <div class='kpi-grid'>{kpi_cards}</div>
  <div class='card'>
    <h2>Тепловая карта «час × день»</h2>
    <p class='muted'>Зелёный — низкая загрузка, жёлтый — рабочая, оранжевый — близко к пределу, красный — перегрузка load &gt; 1,0.</p>
    <div class='heat-grid' style='grid-template-columns:70px repeat({len(hours)}, 1fr)'>
      <div></div>{heat_header}
      {''.join(heat_rows)}
    </div>
    <div class='legend'><span><i style='background:#32d583'></i>&lt; 30%</span><span><i style='background:#fdb022'></i>30–70%</span><span><i style='background:#f79009'></i>70–100%</span><span><i style='background:#d92d20'></i>&gt; 100%</span></div>
  </div>
  <div class='card'>
    <h2>Детализация за {dates[0]}</h2>
    <table><thead><tr><th>Дата</th><th>Час</th><th>Операции</th><th>Ёмкость</th><th>Загрузка</th><th>Перегрузка</th><th>Статус</th></tr></thead>
    <tbody>{table_rows}</tbody></table>
  </div>
</section>
"""


def page_region(region: dict) -> str:
    rows = "".join(
        f"<tr><td class='rank'>{item['rank']}</td><td>{esc(item['pvz_name'])}</td><td>{item['total_ops']}</td>"
        f"<td>{(item['avg_load'] or 0) * 100:.1f}%</td><td>{(item['peak_load'] or 0) * 100:.1f}%</td>"
        f"<td class='{'red' if item['overload_hours'] else ''}'>{item['overload_hours']}</td>"
        f"<td>{len(item['overload_intervals'])}</td></tr>"
        for item in region["items"]
    )
    return f"""
<section class='page' id='region'>
  <div class='doc-head'>
    <div class='badge'>UC3 · региональная сводка</div>
    <h1>Сравнение ПВЗ региона</h1>
    <p>{esc(region['region'])} · {DATE_FROM} — {DATE_TO} · источник: <code>GET /reports/region/summary</code></p>
  </div>
  <div class='summary-line'>
    <span>ПВЗ в регионе: <b>{len(region['items'])}</b></span>
    <span>Всего операций: <b>{region['totals']['total_ops']}</b></span>
    <span>Средняя загрузка: <b>{(region['totals']['avg_load'] or 0) * 100:.1f}%</b></span>
    <span>Часов перегрузки: <b>{region['totals']['overload_hours']}</b></span>
  </div>
  <div class='card'>
    <h2>Рейтинг по средней загрузке</h2>
    <table><thead><tr><th>Место</th><th>ПВЗ</th><th>Операции</th><th>Средняя загрузка</th><th>Пик</th><th>Часы перегрузки</th><th>Интервалы</th></tr></thead>
    <tbody>{rows}</tbody></table>
    <p class='muted'>Рейтинг строится по средней загрузке; для каждой точки возвращаются интервалы перегрузки и предупреждения о днях без расписания.</p>
  </div>
</section>
"""


def page_finance(finance: dict) -> str:
    totals = finance["totals"]
    rows = "".join(
        f"<tr class='{'over' if item['unprofitable'] else ''}'><td>{esc(item['pvz_name'])}</td>"
        f"<td>{item['total_ops']}</td><td>{item['revenue'] or 0:,.0f}</td><td>{item['costs'] or 0:,.0f}</td>"
        f"<td>{item['margin'] or 0:,.0f}</td><td>{(item['profitability'] or 0) * 100:.1f}%</td>"
        f"<td>{(item['roi'] or 0) * 100:.1f}%</td><td>{'убыток' if item['unprofitable'] else 'прибыль'}</td></tr>"
        for item in finance["items"]
    )
    return f"""
<section class='page' id='finance'>
  <div class='doc-head'>
    <div class='badge'>UC6 · юнит-экономика</div>
    <h1>Финансовая эффективность ПВЗ</h1>
    <p>{DATE_FROM} — {DATE_TO} · источник: <code>GET /finance/efficiency</code></p>
  </div>
  <div class='finance-grid'>
    <div class='fin-card'><span>Выручка</span><b>{totals['revenue']:,.0f} ₽</b></div>
    <div class='fin-card'><span>Затраты</span><b>{totals['costs']:,.0f} ₽</b></div>
    <div class='fin-card'><span>Маржа</span><b>{totals['margin']:,.0f} ₽</b></div>
    <div class='fin-card'><span>Рентабельность</span><b>{(totals['profitability'] or 0) * 100:.1f}%</b></div>
    <div class='fin-card'><span>ROI</span><b>{(totals['roi'] or 0) * 100:.1f}%</b></div>
    <div class='fin-card danger'><span>Убыточных ПВЗ</span><b>{totals['unprofitable_pvz']}</b></div>
  </div>
  <div class='card'>
    <h2>Разрез по точкам</h2>
    <table><thead><tr><th>ПВЗ</th><th>Операции</th><th>Выручка</th><th>Затраты</th><th>Маржа</th><th>Рентабельность</th><th>ROI</th><th>Статус</th></tr></thead>
    <tbody>{rows}</tbody></table>
    <p class='muted'>Красным выделены точки с отрицательной маржой. Постоянные затраты распределяются по дням периода действия статьи.</p>
  </div>
</section>
"""


def page_zones(zones: dict, analysis: dict) -> str:
    unprofitable = {item["pvz_id"] for item in analysis["unprofitable"]}
    moscow = map_svg(zones["items"], analysis["pairs"], unprofitable, "Москва")
    spb = map_svg(zones["items"], analysis["pairs"], unprofitable, "Санкт-Петербург")
    pairs = "".join(
        f"<tr><td>{esc(pair['pvz_a_name'])}</td><td>{esc(pair['pvz_b_name'])}</td>"
        f"<td>{pair['distance_m']:,.0f} м</td><td>{pair['overlap_share'] * 100:.1f}%</td>"
        f"<td>{'да' if pair['above_threshold'] else 'нет'}</td></tr>"
        for pair in analysis["pairs"][:12]
    )
    clusters = "".join(
        f"<tr class='{'over' if cluster['unprofitable'] else ''}'><td>{cluster['cluster_id']}</td>"
        f"<td>{', '.join(map(str, cluster['pvz_ids']))}</td><td>{cluster['overlap_count']}</td>"
        f"<td>{'да' if cluster['unprofitable'] else 'нет'}</td><td class='small'>{esc(cluster['recommendation'])}</td></tr>"
        for cluster in analysis["clusters"]
    )
    incomplete = "".join(
        f"<li>{esc(item['name'])} — отсутствуют: {', '.join(item['missing_fields'])}</li>"
        for item in zones["incomplete"]
    )
    return f"""
<section class='page' id='zones'>
  <div class='doc-head'>
    <div class='badge'>UC5 · геоаналитика</div>
    <h1>Карта зон и анализ пересечений</h1>
    <p>Порог 30% · K = 3 · источники: <code>GET /pvz/zones</code>, <code>POST /pvz/zones/analyze</code></p>
  </div>
  <div class='summary-line'>
    <span>ПВЗ с полными геоданными: <b>{len(zones['items'])}</b></span>
    <span>Без полных геоданных: <b>{len(zones['incomplete'])}</b></span>
    <span>Пересечений: <b>{len(analysis['pairs'])}</b></span>
    <span>Кластеров: <b>{len(analysis['clusters'])}</b></span>
    <span>Невыгодных локаций: <b>{len(analysis['unprofitable'])}</b></span>
  </div>
  <div class='map-grid'>
    <div class='card'><h2>Москва</h2>{moscow}</div>
    <div class='card'><h2>Санкт-Петербург</h2>{spb}</div>
  </div>
  <div class='card'>
    <h2>Пересечения зон</h2>
    <table><thead><tr><th>ПВЗ A</th><th>ПВЗ B</th><th>Расстояние</th><th>Доля от меньшей зоны</th><th>Выше порога</th></tr></thead>
    <tbody>{pairs}</tbody></table>
  </div>
  <div class='card'>
    <h2>Кластеры и рекомендации</h2>
    <table><thead><tr><th>Кластер</th><th>ПВЗ</th><th>Пересечений</th><th>Флаг</th><th>Рекомендация</th></tr></thead>
    <tbody>{clusters}</tbody></table>
    <p class='muted'>Красные окружности — «невыгодные локации»: точка пересекается с K и более зонами. Пунктир — значимое пересечение выше порога.</p>
    <p class='muted'>Исключены из анализа: </p><ul class='small'>{incomplete}</ul>
  </div>
</section>
"""


def page_tariffs(tariffs: list[dict], costs: list[dict]) -> str:
    tariff_rows = "".join(
        f"<tr><td>{item['valid_from']}</td><td>{item['valid_to'] or 'по настоящее время'}</td>"
        f"<td>{item['tariff_in']}</td><td>{item['tariff_out']}</td><td>{item['tariff_return']}</td></tr>"
        for item in tariffs
    )
    cost_rows = "".join(
        f"<tr><td>{esc(item['name'])}</td><td>{'постоянная' if item['kind'] == 'fixed' else 'переменная'}</td>"
        f"<td>{item['amount']:,.2f}</td><td>{item['period_from']} — {item['period_to']}</td></tr>"
        for item in costs
    )
    return f"""
<section class='page' id='tariffs'>
  <div class='doc-head'>
    <div class='badge'>UC7 · тарифы и затраты</div>
    <h1>Тарифы, статьи затрат и история</h1>
    <p>ПВЗ Москва-1 · источники: <code>GET /pvz/1/tariffs</code>, <code>GET /pvz/1/costs</code>, <code>GET /tariffs/{{id}}/history</code></p>
  </div>
  <div class='card'>
    <h2>Версии тарифов</h2>
    <table><thead><tr><th>Действует с</th><th>Действует по</th><th>in, ₽</th><th>out, ₽</th><th>return, ₽</th></tr></thead>
    <tbody>{tariff_rows}</tbody></table>
    <p class='muted'>Новая версия автоматически закрывает предыдущую за день до начала. Изменения пишутся в audit_log.</p>
  </div>
  <div class='card'>
    <h2>Статьи затрат</h2>
    <table><thead><tr><th>Статья</th><th>Тип</th><th>Значение, ₽</th><th>Период</th></tr></thead>
    <tbody>{cost_rows}</tbody></table>
    <p class='muted'>Постоянные затраты распределяются по дням, переменные умножаются на количество операций.</p>
  </div>
</section>
"""


CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #eef2f7; font-family: 'Segoe UI', Arial, sans-serif; color: #101828; }
.page { width: 1180px; margin: 28px; background: #fff; border-radius: 22px; padding: 38px 42px; box-shadow: 0 8px 28px rgba(16,24,40,.08); }
.doc-head h1 { margin: 6px 0 8px; font-size: 34px; letter-spacing: -.5px; }
.doc-head p { margin: 0; color: #475467; font-size: 15px; }
.badge { display: inline-block; background: #eef4ff; color: #175cd3; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; }
code { background: #f2f4f7; padding: 2px 6px; border-radius: 6px; font-family: Consolas, monospace; font-size: 13px; }
.summary-line { display: flex; gap: 22px; flex-wrap: wrap; margin: 24px 0; padding: 16px 20px; background: #f8fafc; border: 1px solid #e4e7ec; border-radius: 14px; font-size: 14px; color: #475467; }
.summary-line b { color: #101828; }
.kpi-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 20px 0; }
.kpi-card { border: 1px solid #e4e7ec; border-radius: 14px; padding: 15px; background: #fff; }
.kpi-name { color: #475467; font-size: 12px; min-height: 30px; }
.kpi-value { font-size: 26px; font-weight: 800; margin: 8px 0; }
.kpi-target { font-size: 11px; font-weight: 700; padding: 4px 7px; border-radius: 6px; display: inline-block; }
.kpi-target.ok { color: #067647; background: #ecfdf3; }
.kpi-target.bad { color: #b42318; background: #fef3f2; }
.card { border: 1px solid #e4e7ec; border-radius: 16px; padding: 22px; margin: 18px 0; }
.card h2 { margin: 0 0 6px; font-size: 20px; }
.muted { color: #667085; font-size: 13px; margin: 6px 0 14px; }
.heat-grid { display: grid; gap: 4px; margin-top: 16px; align-items: center; }
.heat-hour { text-align: center; font-size: 11px; color: #667085; font-weight: 700; }
.heat-row { display: contents; }
.heat-day { font-size: 12px; color: #475467; font-weight: 700; }
.hcell { height: 38px; border-radius: 6px; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; color: #101828; }
.legend { display: flex; gap: 20px; margin-top: 14px; font-size: 12px; color: #475467; }
.legend i { width: 14px; height: 14px; border-radius: 4px; display: inline-block; margin-right: 6px; vertical-align: -2px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th { text-align: left; color: #667085; font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: .4px; border-bottom: 1px solid #e4e7ec; padding: 10px 8px; }
td { padding: 9px 8px; border-bottom: 1px solid #f2f4f7; }
tr.over td { background: #fef3f2; color: #b42318; }
tr.over td:first-child { border-left: 3px solid #d92d20; }
.rank { font-weight: 800; color: #175cd3; }
.red { color: #b42318; font-weight: 700; }
.small { font-size: 12px; }
.finance-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin: 22px 0; }
.fin-card { border: 1px solid #e4e7ec; border-radius: 14px; padding: 15px; background: #f8fafc; }
.fin-card span { display: block; color: #667085; font-size: 12px; margin-bottom: 8px; }
.fin-card b { font-size: 20px; }
.fin-card.danger { background: #fef3f2; border-color: #fecdca; }
.fin-card.danger b { color: #b42318; }
.map-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.zone-map { width: 100%; height: auto; border-radius: 14px; border: 1px solid #e4e7ec; }
.empty { padding: 40px; text-align: center; color: #667085; }
ul.small { margin: 4px 0 0 18px; color: #475467; }
"""


def main() -> None:
    analyst = login("analyst")
    geo = login("geoanalyst")
    finance_token = login("finance")

    report = api("/api/v1/reports/load", analyst, {"date_from": DATE_FROM, "date_to": DATE_TO, "page_size": 1000})
    kpi = api("/api/v1/kpi", analyst, {"date_from": DATE_FROM, "date_to": DATE_TO, "pvz_id": 1})
    region = api("/api/v1/reports/region/summary", analyst, {"date_from": DATE_FROM, "date_to": DATE_TO, "region": "Москва"})
    zones = api("/api/v1/pvz/zones", analyst)
    analysis = api_post("/api/v1/pvz/zones/analyze", geo, {"threshold": 0.3, "k": 3})
    finance = api("/api/v1/finance/efficiency", finance_token, {"date_from": DATE_FROM, "date_to": DATE_TO})
    tariffs = api("/api/v1/pvz/1/tariffs", finance_token)
    costs = api("/api/v1/pvz/1/costs", finance_token)

    pages = [
        page_report(report, kpi),
        page_region(region),
        page_finance(finance),
        page_zones(zones, analysis),
        page_tariffs(tariffs["items"], costs["items"]),
    ]
    document = f"""<!doctype html><html lang='ru'><head><meta charset='utf-8'>
<title>Демонстрация данных API</title><style>{CSS}</style></head><body>{''.join(pages)}</body></html>"""
    html_path = Path(__file__).parent / "demo.html"
    html_path.write_text(document, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1260, "height": 1000}, device_scale_factor=2)
        page.goto(html_path.as_uri(), wait_until="networkidle")
        for section in ["report", "region", "finance", "zones", "tariffs"]:
            element = page.locator(f"#{section}")
            element.screenshot(path=str(OUT / f"demo_{section}.png"))
        browser.close()

    for token in (analyst, geo, finance_token):
        request = urllib.request.Request(
            BASE + "/api/v1/auth/logout",
            data=b"",
            headers={"Authorization": f"Bearer {token}"},
            method="POST",
        )
        urllib.request.urlopen(request)
    print("demo images built")


if __name__ == "__main__":
    main()
