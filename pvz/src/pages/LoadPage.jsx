import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ClipboardList,
  Clock3,
  Download,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fetchHeatmap, fetchPvz } from "../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../components/StatePanel";
import StatCard from "../components/StatCard";
import { downloadCSV } from "../utils/csv";
import {
  defaultPeriod,
  formatNumber,
  formatPercent,
  formatShortDate,
  todayKey,
} from "../utils/format";

function average(values) {
  const numbers = values.filter((value) => Number.isFinite(value));
  if (!numbers.length) return null;
  return numbers.reduce((sum, value) => sum + value, 0) / numbers.length;
}

export default function LoadPage({ onToast }) {
  const [period, setPeriod] = useState(() => defaultPeriod(7));
  const [data, setData] = useState(null);
  const [pvzList, setPvzList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;

    Promise.all([
      fetchHeatmap({ date_from: period.dateFrom, date_to: period.dateTo }),
      fetchPvz(),
    ])
      .then(([heatmap, pvz]) => {
        if (!active) return;
        setData(heatmap);
        setPvzList(pvz);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [period.dateFrom, period.dateTo, reloadKey]);

  const pvzById = useMemo(() => {
    const map = new Map();
    pvzList.forEach((item) => map.set(item.id, item));
    return map;
  }, [pvzList]);

  const cells = useMemo(() => data?.cells || [], [data]);
  const hours = useMemo(() => data?.hours || [], [data]);
  const dates = useMemo(() => data?.dates || [], [data]);

  const totalOps = useMemo(
    () => cells.reduce((sum, cell) => sum + (cell.ops || 0), 0),
    [cells]
  );

  const averageLoad = useMemo(
    () => average(cells.map((cell) => cell.load)),
    [cells]
  );

  const perPvz = useMemo(() => {
    const grouped = new Map();
    cells.forEach((cell) => {
      if (!grouped.has(cell.pvz_id)) grouped.set(cell.pvz_id, []);
      grouped.get(cell.pvz_id).push(cell);
    });

    return Array.from(grouped.entries()).map(([pvzId, rows]) => {
      const loadValues = rows
        .filter((row) => Number.isFinite(row.load))
        .map((row) => row.load);
      const pvz = pvzById.get(pvzId);
      return {
        id: pvzId,
        name: pvz?.name || `ПВЗ ${pvzId}`,
        address: pvz?.address || pvz?.region || "—",
        region: pvz?.region || "—",
        capacity: pvz?.capacity_per_hour ?? null,
        ops: rows.reduce((sum, row) => sum + (row.ops || 0), 0),
        avgLoad: average(loadValues),
        overload: rows.some((row) => row.overload),
      };
    });
  }, [cells, pvzById]);

  const overloadedCount = perPvz.filter((item) => item.overload).length;

  const peakHour = useMemo(() => {
    const byHour = new Map();
    cells.forEach((cell) => {
      if (!byHour.has(cell.hour)) byHour.set(cell.hour, []);
      byHour.get(cell.hour).push(cell.load);
    });
    let best = null;
    let bestLoad = -1;
    byHour.forEach((loads, hour) => {
      const value = average(loads);
      if (value !== null && value > bestLoad) {
        bestLoad = value;
        best = hour;
      }
    });
    return best;
  }, [cells]);

  const chartData = useMemo(
    () =>
      dates.map((date) => {
        const dayCells = cells.filter((cell) => cell.date === date);
        return {
          day: formatShortDate(date),
          load: Math.round((average(dayCells.map((cell) => cell.load)) || 0) * 100),
        };
      }),
    [cells, dates]
  );

  const heatmapRows = useMemo(() => {
    const index = new Map();
    cells.forEach((cell) => {
      const key = `${cell.date}|${cell.hour}`;
      if (!index.has(key)) index.set(key, []);
      index.get(key).push(cell.load);
    });

    return dates.map((date) => ({
      date,
      values: hours.map((hour) => average(index.get(`${date}|${hour}`) || [])),
    }));
  }, [cells, dates, hours]);

  const distribution = useMemo(() => {
    const result = { normal: 0, elevated: 0, overload: 0 };
    perPvz.forEach((item) => {
      if (item.overload) {
        result.overload += 1;
      } else if (item.avgLoad !== null && item.avgLoad >= 0.8) {
        result.elevated += 1;
      } else {
        result.normal += 1;
      }
    });
    return result;
  }, [perPvz]);

  const comparisonRows = useMemo(
    () =>
      [...perPvz].sort((a, b) => (b.avgLoad || 0) - (a.avgLoad || 0)),
    [perPvz]
  );

  function exportReport() {
    const rows = [
      ["Пункт выдачи", "Регион", "Операции", "Ёмкость, шт/час", "Загрузка, %", "Состояние"],
      ...comparisonRows.map((row) => [
        row.name,
        row.region,
        row.ops,
        row.capacity ?? "—",
        row.avgLoad === null ? "—" : (row.avgLoad * 100).toFixed(1),
        row.overload ? "Перегрузка" : "Норма",
      ]),
    ];
    downloadCSV(
      `pvz-load-report_${period.dateFrom}_${period.dateTo}.csv`,
      rows
    );
    onToast("Экспорт отчёта по загрузке подготовлен");
  }

  function changePeriod(nextPeriod) {
    setLoading(true);
    setError("");
    setPeriod(nextPeriod);
  }

  function changeQuickRange(days) {
    changePeriod(defaultPeriod(days));
  }

  function reload() {
    setLoading(true);
    setError("");
    setReloadKey((value) => value + 1);
  }

  if (loading) return <LoadingState label="Считаем загрузку ПВЗ..." />;
  if (error) {
    return <ErrorState message={error} onRetry={reload} />;
  }
  if (!cells.length) {
    return <EmptyState message="За выбранный период данных нет" />;
  }

  const maxColumns = Math.max(hours.length, 1);

  return (
    <>
      <div className="period-controls">
        <label className="field period-field">
          <span>Начало периода</span>
          <input
            type="date"
            value={period.dateFrom}
            max={period.dateTo}
            onChange={(event) =>
              changePeriod({ ...period, dateFrom: event.target.value })
            }
          />
        </label>
        <label className="field period-field">
          <span>Конец периода</span>
          <input
            type="date"
            value={period.dateTo}
            min={period.dateFrom}
            max={todayKey()}
            onChange={(event) =>
              changePeriod({ ...period, dateTo: event.target.value })
            }
          />
        </label>
        <div className="quick-range">
          <button type="button" className="secondary-button" onClick={() => changeQuickRange(7)}>
            7 дней
          </button>
          <button type="button" className="secondary-button" onClick={() => changeQuickRange(30)}>
            30 дней
          </button>
        </div>
      </div>

      {(data?.messages || []).length > 0 && (
        <div className="report-messages">
          <AlertTriangle size={18} />
          <div>
            <strong>Замечания по расписанию</strong>
            <ul>
              {data.messages.slice(0, 6).map((message, index) => (
                <li key={`${message.code}-${index}`}>{message.message}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      <div className="stats-grid">
        <StatCard
          icon={Activity}
          label="Средняя загрузка"
          value={averageLoad === null ? "—" : formatPercent(averageLoad * 100)}
          change="Средняя по всем ПВЗ"
          tone="blue"
        />
        <StatCard
          icon={ClipboardList}
          label="Всего операций"
          value={formatNumber(totalOps)}
          change="За выбранный период"
          tone="purple"
        />
        <StatCard
          icon={AlertTriangle}
          label="Перегруженные ПВЗ"
          value={String(overloadedCount)}
          change={`Из ${perPvz.length} пунктов`}
          tone="orange"
        />
        <StatCard
          icon={Clock3}
          label="Пиковый час"
          value={peakHour === null ? "—" : `${String(peakHour).padStart(2, "0")}:00`}
          change="Максимальная средняя нагрузка"
          tone="green"
        />
      </div>

      <div className="analytics-grid">
        <section className="panel chart-panel">
          <div className="panel-heading">
            <div>
              <h2>Динамика загрузки</h2>
              <p>Средняя загрузка по дням, %</p>
            </div>
            <span className="chart-period">
              {formatShortDate(period.dateFrom)} — {formatShortDate(period.dateTo)}
            </span>
          </div>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="loadGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#5979e8" stopOpacity={0.24} />
                    <stop offset="100%" stopColor="#5979e8" stopOpacity={0.01} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#edf0f5" vertical={false} />
                <XAxis dataKey="day" axisLine={false} tickLine={false} />
                <YAxis
                  domain={[0, "auto"]}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(value) => `${value}%`}
                />
                <Tooltip
                  formatter={(value) => [`${value}%`, "Загрузка"]}
                />
                <Area
                  type="monotone"
                  dataKey="load"
                  stroke="#5979e8"
                  strokeWidth={3}
                  fill="url(#loadGradient)"
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="panel capacity-panel">
          <div className="panel-heading">
            <div>
              <h2>Состояние сети</h2>
              <p>Распределение ПВЗ по загрузке</p>
            </div>
          </div>

          <div className="capacity-total">
            <strong>{perPvz.length}</strong>
            <span>пунктов выдачи</span>
          </div>

          <div className="capacity-row">
            <div className="capacity-label">
              <span>
                <i className="legend-dot green" />
                Нормальная
              </span>
              <strong>{distribution.normal}</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill green-fill"
                style={{
                  width: `${perPvz.length ? (distribution.normal / perPvz.length) * 100 : 0}%`,
                }}
              />
            </div>
          </div>

          <div className="capacity-row">
            <div className="capacity-label">
              <span>
                <i className="legend-dot orange" />
                Повышенная
              </span>
              <strong>{distribution.elevated}</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill orange-fill"
                style={{
                  width: `${perPvz.length ? (distribution.elevated / perPvz.length) * 100 : 0}%`,
                }}
              />
            </div>
          </div>

          <div className="capacity-row">
            <div className="capacity-label">
              <span>
                <i className="legend-dot red" />
                Перегрузка
              </span>
              <strong>{distribution.overload}</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill red-fill"
                style={{
                  width: `${perPvz.length ? (distribution.overload / perPvz.length) * 100 : 0}%`,
                }}
              />
            </div>
          </div>
        </section>
      </div>

      <section className="panel heatmap-panel">
        <div className="panel-heading">
          <div>
            <h2>Тепловая карта загрузки</h2>
            <p>Средняя интенсивность операций по дням и часам</p>
          </div>
          <span className="chart-period">Загрузка, % от ёмкости</span>
        </div>

        <div className="heatmap-scroll">
          <div className="heatmap">
            <div
              className="heatmap-row heatmap-header"
              style={{
                gridTemplateColumns: `55px repeat(${maxColumns}, minmax(52px, 1fr))`,
              }}
            >
              <span />
              {hours.map((hour) => (
                <span key={hour}>{String(hour).padStart(2, "0")}:00</span>
              ))}
            </div>

            {heatmapRows.map((row) => (
              <div
                className="heatmap-row"
                key={row.date}
                style={{
                  gridTemplateColumns: `55px repeat(${maxColumns}, minmax(52px, 1fr))`,
                }}
              >
                <strong>{formatShortDate(row.date)}</strong>
                {row.values.map((value, index) => (
                  <div
                    key={index}
                    className={`heat-cell ${value === null ? "empty" : ""}`}
                    style={
                      value === null
                        ? undefined
                        : {
                            backgroundColor: `rgba(79, 112, 225, ${
                              0.08 + Math.min(value, 1.2) / 1.25
                            })`,
                          }
                    }
                    title={
                      value === null
                        ? "Нет данных"
                        : `${formatShortDate(row.date)}, ${hours[index]}:00 — ${Math.round(
                            value * 100
                          )}%`
                    }
                  >
                    {value === null ? "—" : Math.round(value * 100)}
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>

        <div className="heatmap-legend">
          <span>Низкая</span>
          <i style={{ background: "#edf1fc" }} />
          <i style={{ background: "#cbd5f7" }} />
          <i style={{ background: "#899eea" }} />
          <i style={{ background: "#4f70d8" }} />
          <span>Высокая</span>
        </div>
      </section>

      <section className="panel table-panel">
        <div className="panel-heading">
          <div>
            <h2>Сравнение пунктов выдачи</h2>
            <p>Показатели за выбранный период</p>
          </div>
          <button type="button" className="secondary-button" onClick={exportReport}>
            <Download size={16} />
            Экспорт
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Пункт выдачи</th>
                <th>Расположение</th>
                <th>Операции</th>
                <th>Ёмкость</th>
                <th>Загрузка</th>
                <th>Состояние</th>
              </tr>
            </thead>
            <tbody>
              {comparisonRows.map((row) => (
                <tr key={row.id}>
                  <td className="id-cell">{row.name}</td>
                  <td>{row.address}</td>
                  <td>{formatNumber(row.ops)}</td>
                  <td>{row.capacity ?? "—"}</td>
                  <td>
                    <strong>
                      {row.avgLoad === null
                        ? "—"
                        : formatPercent(row.avgLoad * 100)}
                    </strong>
                  </td>
                  <td>
                    <span
                      className={row.overload ? "status-warning" : "status-success"}
                    >
                      {row.overload ? "Перегрузка" : "Норма"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
