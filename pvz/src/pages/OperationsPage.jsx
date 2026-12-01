import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  Download,
  Plus,
  RefreshCw,
  RotateCcw,
} from "lucide-react";

import { createOperation, fetchOperations, fetchPvz } from "../api/endpoints";
import { useAuth } from "../auth/context";
import { canCreateOperations } from "../auth/roles";
import { EmptyState, ErrorState, LoadingState } from "../components/StatePanel";
import { downloadCSV } from "../utils/csv";
import {
  formatDate,
  formatNumber,
  formatTime,
  moscowDateKey,
  todayKey,
} from "../utils/format";

const PAGE_SIZE = 500;

const TYPE_LABELS = {
  in: "Поступление",
  out: "Выдача",
  return: "Возврат",
};

function orderFromOpId(opId) {
  const index = String(opId).indexOf("#");
  return index === -1 ? String(opId) : String(opId).slice(0, index);
}

function operationLabel(type) {
  return TYPE_LABELS[type] || "Неизвестная операция";
}

export default function OperationsPage({ search, onToast }) {
  const { user } = useAuth();
  const canCreate = canCreateOperations(user.role);

  const [pvzList, setPvzList] = useState([]);
  const [operations, setOperations] = useState([]);
  const [totalOperations, setTotalOperations] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [type, setType] = useState("in");
  const [orderId, setOrderId] = useState("");
  const [pvzId, setPvzId] = useState("");
  const [date, setDate] = useState(todayKey());
  const [time, setTime] = useState("12:00");
  const [operationFilter, setOperationFilter] = useState("all");

  const loadOperations = useCallback(async () => {
    const data = await fetchOperations({ page_size: PAGE_SIZE });
    setOperations(data.items || []);
    setTotalOperations(data.total || 0);
    return data.items || [];
  }, []);

  useEffect(() => {
    let active = true;

    Promise.all([
      fetchPvz(),
      fetchOperations({ page_size: PAGE_SIZE }),
    ])
      .then(([pvz, data]) => {
        if (!active) return;
        setPvzList(pvz);
        setPvzId(pvz[0] ? String(pvz[0].id) : "");
        setOperations(data.items || []);
        setTotalOperations(data.total || 0);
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
  }, []);

  const pvzNameById = useMemo(() => {
    const map = new Map();
    pvzList.forEach((item) => map.set(item.id, item.name));
    return map;
  }, [pvzList]);

  const filteredOperations = useMemo(() => {
    const query = search.trim().toLowerCase();

    return operations.filter((item) => {
      const order = orderFromOpId(item.op_id).toLowerCase();
      const pvzName = (pvzNameById.get(item.pvz_id) || "").toLowerCase();
      const matchesSearch =
        !query ||
        order.includes(query) ||
        String(item.op_id).toLowerCase().includes(query) ||
        pvzName.includes(query);
      const matchesType =
        operationFilter === "all" || item.type === operationFilter;
      return matchesSearch && matchesType;
    });
  }, [operations, search, operationFilter, pvzNameById]);

  const today = todayKey();
  const todayOperations = useMemo(
    () => operations.filter((item) => moscowDateKey(item.ts) === today),
    [operations, today]
  );

  const countByType = (operationType) =>
    todayOperations.filter((item) => item.type === operationType).length;

  async function handleSubmit(event) {
    event.preventDefault();

    const order = orderId.trim();
    if (!order) {
      onToast("Укажите номер заказа", "error");
      return;
    }
    if (!pvzId) {
      onToast("Выберите пункт выдачи", "error");
      return;
    }

    setSubmitting(true);
    try {
      const history = await fetchOperations({
        op_id_prefix: `${order}#`,
        page_size: 1000,
      });
      const orderOperations = history.items || [];

      if (orderOperations.some((item) => item.pvz_id !== Number(pvzId))) {
        throw new Error("Заказ уже зарегистрирован в другом ПВЗ");
      }

      const hasIn = orderOperations.some((item) => item.type === "in");
      const hasOut = orderOperations.some((item) => item.type === "out");
      const hasReturn = orderOperations.some((item) => item.type === "return");

      if (type === "in" && orderOperations.length > 0) {
        throw new Error(
          "Для этого заказа уже существуют операции. Повторное поступление запрещено."
        );
      }

      if (type === "out") {
        if (!hasIn) {
          throw new Error(
            "Нельзя выдать заказ: поступление в ПВЗ не зарегистрировано."
          );
        }
        if (hasReturn) throw new Error("Заказ уже возвращён. Выдача запрещена.");
        if (hasOut) throw new Error("Заказ уже выдавался. Повторная выдача запрещена.");
      }

      if (type === "return") {
        if (!hasIn) {
          throw new Error("Нельзя оформить возврат: заказ не поступал в ПВЗ.");
        }
        if (hasReturn) {
          throw new Error("Для этого заказа возврат уже зарегистрирован.");
        }
      }

      const response = await createOperation({
        op_id: `${order}#${type}-${Date.now()}`,
        pvz_id: Number(pvzId),
        type,
        ts: `${date}T${time}:00`,
        quantity: 1,
        comment: `Заказ ${order}`,
      });

      onToast(
        response?.duplicate
          ? "Такая операция уже была зарегистрирована"
          : "Операция успешно зарегистрирована"
      );
      setOrderId("");
      await loadOperations();
    } catch (requestError) {
      onToast(requestError.message || "Не удалось зарегистрировать операцию", "error");
    } finally {
      setSubmitting(false);
    }
  }

  function resetForm() {
    setOrderId("");
    setType("in");
    setPvzId(pvzList[0] ? String(pvzList[0].id) : "");
    setDate(todayKey());
    setTime("12:00");
  }

  async function refresh() {
    try {
      await loadOperations();
      onToast("Список операций обновлён");
    } catch (requestError) {
      onToast(requestError.message, "error");
    }
  }

  function exportCSV() {
    const rows = [
      ["ID операции", "Заказ", "Тип", "ПВЗ", "Дата", "Время", "Статус"],
      ...filteredOperations.map((item) => [
        item.op_id,
        orderFromOpId(item.op_id),
        operationLabel(item.type),
        pvzNameById.get(item.pvz_id) || `ПВЗ ${item.pvz_id}`,
        formatDate(item.ts),
        formatTime(item.ts),
        "Успешно",
      ]),
    ];
    downloadCSV("pvz-operations.csv", rows);
    onToast("Экспорт операций подготовлен");
  }

  if (loading) return <LoadingState label="Загружаем операции..." />;
  if (error) {
    return (
      <ErrorState
        message={error}
        onRetry={() => window.location.reload()}
      />
    );
  }

  return (
    <>
      <div className="operator-grid">
        <section className="panel operation-form-panel">
          <div className="panel-heading">
            <div>
              <h2>Новая операция</h2>
              <p>Заполните данные для регистрации операции</p>
            </div>
            <span className="demo-badge">API</span>
          </div>

          {canCreate ? (
            <form onSubmit={handleSubmit}>
              <div className="field-label">Тип операции</div>

              <div className="type-options">
                <button
                  type="button"
                  className={`type-option ${type === "in" ? "selected" : ""}`}
                  onClick={() => setType("in")}
                >
                  <ArrowDownRight size={18} />
                  Поступление
                </button>
                <button
                  type="button"
                  className={`type-option ${type === "out" ? "selected" : ""}`}
                  onClick={() => setType("out")}
                >
                  <ArrowUpRight size={18} />
                  Выдача
                </button>
                <button
                  type="button"
                  className={`type-option ${type === "return" ? "selected" : ""}`}
                  onClick={() => setType("return")}
                >
                  <RotateCcw size={17} />
                  Возврат
                </button>
              </div>

              <div className="form-grid">
                <label className="field full-width">
                  <span>Номер заказа *</span>
                  <input
                    value={orderId}
                    onChange={(event) => setOrderId(event.target.value)}
                    placeholder="Например, WB-78421"
                    required
                  />
                </label>

                <label className="field">
                  <span>Пункт выдачи</span>
                  <select
                    value={pvzId}
                    onChange={(event) => setPvzId(event.target.value)}
                  >
                    {pvzList.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  <span>Дата операции</span>
                  <input
                    type="date"
                    value={date}
                    onChange={(event) => setDate(event.target.value)}
                    required
                  />
                </label>

                <label className="field">
                  <span>Время операции</span>
                  <input
                    type="time"
                    value={time}
                    onChange={(event) => setTime(event.target.value)}
                    required
                  />
                </label>
              </div>

              <div className="form-info">
                <CheckCircle2 size={17} />
                <span>
                  Операция сохраняется на сервере. Время указано в часовом
                  поясе ПВЗ (Europe/Moscow).
                </span>
              </div>

              <div className="form-actions">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={resetForm}
                  disabled={submitting}
                >
                  Очистить
                </button>
                <button
                  type="submit"
                  className="primary-button"
                  disabled={submitting}
                >
                  <Plus size={18} />
                  {submitting ? "Регистрируем..." : "Зарегистрировать"}
                </button>
              </div>
            </form>
          ) : (
            <div className="readonly-note">
              <CheckCircle2 size={18} />
              <div>
                <strong>Режим просмотра</strong>
                <span>
                  Регистрировать операции могут только оператор и администратор
                  ПВЗ. Доступные операции отображаются в таблице ниже.
                </span>
              </div>
            </div>
          )}
        </section>

        <div className="operator-side">
          <section className="panel today-panel">
            <div className="panel-heading">
              <div>
                <h2>Сводка за сегодня</h2>
                <p>Все доступные пункты выдачи</p>
              </div>
              <div className="small-icon-box">
                <Activity size={19} />
              </div>
            </div>

            <div className="today-total">
              <strong>{todayOperations.length}</strong>
              <span>Всего операций</span>
            </div>

            <div className="summary-row">
              <span>
                <i className="legend-dot green" />
                Поступления
              </span>
              <strong>{countByType("in")}</strong>
            </div>
            <div className="summary-row">
              <span>
                <i className="legend-dot blue" />
                Выдачи
              </span>
              <strong>{countByType("out")}</strong>
            </div>
            <div className="summary-row">
              <span>
                <i className="legend-dot orange" />
                Возвраты
              </span>
              <strong>{countByType("return")}</strong>
            </div>
          </section>

          <section className="panel status-panel">
            <div className="status-heading">
              <div className="status-icon">
                <CheckCircle2 size={19} />
              </div>
              <div>
                <strong>Система активна</strong>
                <span>Данные из API</span>
              </div>
            </div>

            <div className="status-line">
              <span>Подключение к Backend</span>
              <span className="status-online">Подключено</span>
            </div>
            <div className="status-line">
              <span>Загружено операций</span>
              <span className="status-online">{formatNumber(totalOperations)}</span>
            </div>
          </section>
        </div>
      </div>

      <section className="panel table-panel">
        <div className="panel-heading table-heading">
          <div>
            <h2>Последние операции</h2>
            <p>История зарегистрированных операций</p>
          </div>

          <div className="table-actions">
            <select
              className="filter-select"
              value={operationFilter}
              onChange={(event) => setOperationFilter(event.target.value)}
            >
              <option value="all">Все операции</option>
              <option value="in">Поступления</option>
              <option value="out">Выдачи</option>
              <option value="return">Возвраты</option>
            </select>
            <button type="button" className="secondary-button" onClick={refresh}>
              <RefreshCw size={16} />
              Обновить
            </button>
            <button type="button" className="secondary-button" onClick={exportCSV}>
              <Download size={16} />
              Экспорт
            </button>
          </div>
        </div>

        {filteredOperations.length === 0 ? (
          <EmptyState message="Операции не найдены" />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID операции</th>
                  <th>Заказ</th>
                  <th>Тип операции</th>
                  <th>Пункт выдачи</th>
                  <th>Дата</th>
                  <th>Время</th>
                  <th>Статус</th>
                </tr>
              </thead>
              <tbody>
                {filteredOperations.map((item) => (
                  <tr key={item.id}>
                    <td className="id-cell" title={item.op_id}>
                      OP-{item.id}
                    </td>
                    <td>{orderFromOpId(item.op_id)}</td>
                    <td>
                      <span className={`operation-type ${item.type}`}>
                        {operationLabel(item.type)}
                      </span>
                    </td>
                    <td>
                      {pvzNameById.get(item.pvz_id) || `ПВЗ ${item.pvz_id}`}
                    </td>
                    <td>{formatDate(item.ts)}</td>
                    <td>{formatTime(item.ts)}</td>
                    <td>
                      <span className="status-success">
                        <CheckCircle2 size={14} />
                        Успешно
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="table-footer">
          Показано записей: {filteredOperations.length}
          <span>Данные загружены из API</span>
        </div>
      </section>
    </>
  );
}
