import { useEffect, useState } from "react";
import { CalendarDays, Loader2 } from "lucide-react";

import "./App.css";
import { useAuth } from "./auth/context";
import { canAccessPage, defaultPageForRole, PAGE_INFO } from "./auth/roles";
import LoginPage from "./components/LoginPage";
import Sidebar from "./components/Sidebar";
import Toast from "./components/Toast";
import Topbar from "./components/Topbar";
import FinancePage from "./pages/FinancePage";
import LoadPage from "./pages/LoadPage";
import OperationsPage from "./pages/OperationsPage";
import ZonesMapPage from "./pages/ZonesMapPage";
import { todayLabel } from "./utils/format";

function App() {
  const { user, status, logout } = useAuth();

  const [page, setPage] = useState(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [toast, setToast] = useState(null);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = window.setTimeout(() => setToast(null), 4000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  if (status === "loading") {
    return (
      <div className="boot-screen">
        <Loader2 size={26} className="spin" />
        <span>Подключаемся к серверу...</span>
      </div>
    );
  }

  if (status !== "authenticated" || !user) {
    return <LoginPage />;
  }

  const safePage =
    page && canAccessPage(user.role, page)
      ? page
      : defaultPageForRole(user.role);
  const currentPage = PAGE_INFO[safePage] || PAGE_INFO.operations;

  function showToast(message, kind = "success") {
    setToast({ message, kind, id: Date.now() });
  }

  function navigate(nextPage) {
    setPage(nextPage);
    setMobileOpen(false);
    setSearch("");
  }

  async function handleLogout() {
    await logout();
    setPage(null);
    setSearch("");
    setMobileOpen(false);
  }

  return (
    <div className="app-shell">
      {mobileOpen && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileOpen(false)}
          aria-label="Закрыть меню"
        />
      )}

      <Sidebar
        user={user}
        page={safePage}
        onNavigate={navigate}
        onLogout={handleLogout}
        mobileOpen={mobileOpen}
      />

      <div className="main-area">
        <Topbar
          user={user}
          pageTitle={currentPage.title}
          search={safePage === "operations" ? search : undefined}
          onSearch={safePage === "operations" ? setSearch : null}
          onOpenMenu={() => setMobileOpen(true)}
          onNotify={() => showToast("Новых уведомлений нет")}
        />

        <main className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">{currentPage.eyebrow}</div>
              <h1>{currentPage.title}</h1>
              <p>{currentPage.description}</p>
            </div>

            <div className="heading-actions">
              <div className="date-chip">
                <CalendarDays size={17} />
                {todayLabel()}
              </div>
            </div>
          </div>

          {safePage === "operations" && (
            <OperationsPage search={search} onToast={showToast} />
          )}
          {safePage === "load" && <LoadPage onToast={showToast} />}
          {safePage === "finance" && <FinancePage onToast={showToast} />}
          {safePage === "map" && <ZonesMapPage onToast={showToast} />}
        </main>

        <footer className="app-footer">
          <span>PVZ Monitor · Рабочая версия</span>
          <span>Данные: FastAPI API</span>
        </footer>
      </div>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}

export default App;
