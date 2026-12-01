import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  Download,
  TrendingUp,
  Wallet,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fetchFinance } from "../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../components/StatePanel";
import StatCard from "../components/StatCard";
import { downloadCSV } from "../utils/csv";
import {
  defaultPeriod,
  formatMoney,
  formatNumber,
  formatPercent,
  lastMonths,
  todayKey,
} from "../utils/format";

export default function FinancePage({ onToast }) {
  const [period, setPeriod] = useState(() => defaultPeriod(14));
  const [data, setData] = useState(null);
  const [monthlyData, setMonthlyData] = useState([]);
  const [monthlyLoading, setMonthlyLoading] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;

    fetchFinance({ date_from: period.dateFrom, date_to: period.dateTo })
      .then((response) => {
        if (active) setData(response);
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

  useEffect(() => {
    let active = true;

    Promise.all(
      lastMonths(6).map(async (month) => {
        const response = await fetchFinance({
          date_from: month.dateFrom,
          date_to: month.dateTo,
        });
        return {
          month: month.label,
          revenue: Math.round((response.totals?.revenue || 0) / 1000),
          expenses: Math.round((response.totals?.costs || 0) / 1000),
        };
      })
    )
      .then((rows) => {
        if (active) setMonthlyData(rows);
      })
      .catch(() => {
        if (active) setMonthlyData([]);
      })
      .finally(() => {
        if (active) setMonthlyLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  const totals = data?.totals || {};
  const items = useMemo(() => data?.items || [], [data]);
  const warnings = data?.warnings || [];

  const marginPositive = (totals.margin || 0) >= 0;

  function exportReport() {
    const rows = [
      [
        "Пункт выдачи",
        "Регион",
        "Операции",
        "Выручка, ₽",
        "Затраты, ₽",
        "Прибыль, ₽",
        "Рентабельность, %",
        "ROI, %",
      ],
      ...items.map((item) => [
        item.pvz_name,
        item.region,
        item.total_ops,
        item.revenue ?? "—",
        item.costs ?? "—",
        item.margin ?? "—",
        item.profitability === null ? "—" : (item.profitability * 100).toFixed(1),
        item.roi === null ? "—" : (item.roi * 100).toFixed(1),
      ]),
    ];
    downloadCSV(
      `pvz-finance-report_${period.dateFrom}_${period.dateTo}.csv`,
      rows
    );
    onToast("Экспорт финансового отчёта подготовлен");
  }

  function changePeriod(nextPeriod) {
    setLoading(true);
    setError("");
    setPeriod(nextPeriod);
  }

  function reload() {
    setLoading(true);
    setMonthlyLoading(true);
    setError("");
    setReloadKey((value) => value + 1);
  }

  if (loading && !data) return <LoadingState label="Считаем финансовые показатели..." />;

  if (error) {
    return <ErrorState message={error} onRetry={reload} />;
  }

  if (!data) return <EmptyState message="Нет финансовых данных" />;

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
          <button
            type="button"
            className="secondary-button"
            onClick={() => changePeriod(defaultPeriod(14))}
          >
            14 дней
          </button>
          <button
            type="button"
            className="secondary-button"
            onClick={() => changePeriod(defaultPeriod(30))}
          >
            30 дней
          </button>
        </div>
      </div>

      {warnings.length > 0 && (
        <div className="report-messages warning">
          <Activity size={18} />
          <div>
            <strong>Замечания расчёта</strong>
            <ul>
              {warnings.slice(0, 5).map((warning, index) => (
                <li key={index}>{warning}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      <div className="stats-grid">
        <StatCard
          icon={Wallet}
          label="Общая выручка"
          value={formatMoney(totals.revenue)}
          change="За выбранный период"
          tone="green"
        />
        <StatCard
          icon={ArrowDownRight}
          label="Операционные затраты"
          value={formatMoney(totals.costs)}
          change="За выбранный период"
          tone="orange"
        />
        <StatCard
          icon={TrendingUp}
          label="Прибыль"
          value={formatMoney(totals.margin)}
          change={`Операций: ${formatNumber(totals.total_ops)}`}
          tone="blue"
        />
        <StatCard
          icon={Activity}
          label="Рентабельность"
          value={
            totals.profitability === null
              ? "—"
              : formatPercent(totals.profitability * 100)
          }
          change={`Убыточных ПВЗ: ${totals.unprofitable_pvz ?? 0}`}
          tone="purple"
        />
      </div>

      <div className="analytics-grid finance-grid">
        <section className="panel chart-panel">
          <div className="panel-heading">
            <div>
              <h2>Выручка и затраты</h2>
              <p>Динамика за шесть месяцев, тыс. ₽</p>
            </div>
            <span className="chart-period">Последние 6 месяцев</span>
          </div>

          <div className="chart-container">
            {monthlyLoading ? (
              <LoadingState label="Считаем динамику за 6 месяцев..." />
            ) : monthlyData.length === 0 ? (
              <EmptyState message="Нет данных для графика" />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={monthlyData} barGap={7}>
                  <CartesianGrid stroke="#edf0f5" vertical={false} />
                  <XAxis dataKey="month" axisLine={false} tickLine={false} />
                  <YAxis axisLine={false} tickLine={false} />
                  <Tooltip formatter={(value) => [`${value} тыс. ₽`]} />
                  <Bar
                    dataKey="revenue"
                    name="Выручка"
                    fill="#5979e8"
                    radius={[5, 5, 0, 0]}
                    isAnimationActive={false}
                  />
                  <Bar
                    dataKey="expenses"
                    name="Затраты"
                    fill="#a9b8e9"
                    radius={[5, 5, 0, 0]}
                    isAnimationActive={false}
                  />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          <div className="chart-legend">
            <span>
              <i className="legend-dot blue" />
              Выручка
            </span>
            <span>
              <i className="legend-dot lavender" />
              Затраты
            </span>
          </div>
        </section>

        <section className="panel profit-panel">
          <div className="panel-heading">
            <div>
              <h2>Финансовый результат</h2>
              <p>За выбранный период</p>
            </div>
          </div>

          <div className={`profit-number ${marginPositive ? "" : "negative-value"}`}>
            {formatMoney(totals.margin)}
          </div>

          <div className="profit-caption">Расчётная прибыль сети</div>

          <div className="profit-breakdown">
            <div>
              <span>Выручка</span>
              <strong>{formatMoney(totals.revenue)}</strong>
            </div>
            <div>
              <span>Затраты</span>
              <strong>{formatMoney(totals.costs)}</strong>
            </div>
            <div>
              <span>Маржа</span>
              <strong className={marginPositive ? "positive-value" : "negative-value"}>
                {totals.profitability === null
                  ? "—"
                  : formatPercent(totals.profitability * 100)}
              </strong>
            </div>
          </div>

          <div className={`profit-note ${marginPositive ? "" : "negative"}`}>
            <TrendingUp size={17} />
            {marginPositive
              ? "Положительная динамика за выбранный период"
              : "Отрицательная маржа: часть точек убыточна"}
          </div>
        </section>
      </div>

      <section className="panel table-panel">
        <div className="panel-heading">
          <div>
            <h2>Финансовые показатели ПВЗ</h2>
            <p>Расчёт по данным API за выбранный период</p>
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
                <th>Выручка</th>
                <th>Затраты</th>
                <th>Прибыль</th>
                <th>Рентабельность</th>
                <th>Состояние</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.pvz_id}>
                  <td className="id-cell">{item.pvz_name}</td>
                  <td>{formatMoney(item.revenue)}</td>
                  <td>{formatMoney(item.costs)}</td>
                  <td className={item.margin < 0 ? "negative-value" : ""}>
                    {formatMoney(item.margin)}
                  </td>
                  <td>
                    <span
                      className={
                        item.profitability === null
                          ? ""
                          : item.profitability < 0
                            ? "negative-value"
                            : "positive-value"
                      }
                    >
                      {item.profitability === null
                        ? "—"
                        : formatPercent(item.profitability * 100)}
                    </span>
                  </td>
                  <td>
                    <span
                      className={
                        item.unprofitable ? "status-warning" : "status-success"
                      }
                      title={(item.warnings || []).join("; ")}
                    >
                      {item.unprofitable ? "Убыточный" : "Прибыльный"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="table-footer">
          Показано записей: {items.length}
          <span>
            {formatShortRange(period.dateFrom, period.dateTo)}
          </span>
        </div>
      </section>
    </>
  );
}

function formatShortRange(dateFrom, dateTo) {
  const format = (value) => {
    const [, month, day] = value.split("-");
    return `${day}.${month}`;
  };
  return `${format(dateFrom)} — ${format(dateTo)}`;
}
