import { useState } from "react";
import { CheckCircle2, LogIn, Package } from "lucide-react";

import { useAuth } from "../auth/context";

const DEMO_PASSWORD = "Passw0rd!";

const DEMO_USERS = [
  { username: "operator1", role: "Оператор ПВЗ" },
  { username: "pvz_admin1", role: "Администратор ПВЗ" },
  { username: "supervisor_msk", role: "Супервайзер · Москва" },
  { username: "analyst", role: "Операционный аналитик" },
  { username: "finance", role: "Финансовый контролёр" },
  { username: "geoanalyst", role: "Геоаналитик" },
];

const FEATURES = [
  "Регистрация операций с проверкой расписания ПВЗ",
  "Отчёты загрузки и тепловая карта по часам",
  "Финансовая эффективность и маржинальность",
  "Карта зон обслуживания и анализ пересечений",
];

export default function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("analyst");
  const [password, setPassword] = useState(DEMO_PASSWORD);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function pickUser(user) {
    setUsername(user.username);
    setPassword(DEMO_PASSWORD);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(username.trim(), password);
    } catch (requestError) {
      setError(requestError.message || "Не удалось выполнить вход");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="login-shell">
      <section className="login-hero">
        <div className="brand login-brand">
          <div className="brand-mark">
            <Package size={22} />
          </div>
          <div className="brand-name">
            PVZ<span>MONITOR</span>
          </div>
        </div>

        <div>
          <div className="eyebrow login-eyebrow">СИСТЕМА МОНИТОРИНГА</div>
          <h1>Почасовая загрузка и эффективность пунктов выдачи</h1>
          <p>
            Рабочее место оператора, аналитика и геоаналитика. Данные
            загружаются напрямую из API, доступ ограничен ролью пользователя.
          </p>
        </div>

        <ul className="login-features">
          {FEATURES.map((feature) => (
            <li key={feature}>
              <CheckCircle2 size={18} />
              <span>{feature}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="login-panel">
        <div className="login-card">
          <div className="login-card-heading">
            <div className="small-icon-box">
              <LogIn size={20} />
            </div>
            <div>
              <h2>Вход в систему</h2>
              <p>Используйте демонстрационную учётную запись</p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="login-form">
            <label className="field">
              <span>Логин</span>
              <input
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="username"
                required
              />
            </label>

            <label className="field">
              <span>Пароль</span>
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                required
              />
            </label>

            {error && <div className="login-error">{error}</div>}

            <button
              type="submit"
              className="primary-button login-submit"
              disabled={submitting}
            >
              {submitting ? "Выполняется вход..." : "Войти"}
            </button>
          </form>

          <div className="demo-users">
            <div className="demo-users-title">
              Демо-пользователи <span>пароль {DEMO_PASSWORD}</span>
            </div>
            <div className="demo-users-grid">
              {DEMO_USERS.map((user) => (
                <button
                  key={user.username}
                  type="button"
                  className={`demo-user ${
                    username === user.username ? "selected" : ""
                  }`}
                  onClick={() => pickUser(user)}
                >
                  <strong>{user.username}</strong>
                  <span>{user.role}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
