import { Activity, ClipboardList, LogOut, MapPin, Package, Wallet } from "lucide-react";

import { canAccessPage, ROLE_LABELS } from "../auth/roles";

const NAV_ITEMS = [
  { id: "operations", label: "Операции", icon: ClipboardList },
  { id: "load", label: "Загрузка ПВЗ", icon: Activity },
  { id: "finance", label: "Финансы", icon: Wallet },
  { id: "map", label: "Карта зон", icon: MapPin },
];

export default function Sidebar({
  user,
  page,
  onNavigate,
  onLogout,
  mobileOpen,
}) {
  const visibleItems = NAV_ITEMS.filter((item) =>
    canAccessPage(user.role, item.id)
  );

  const region = user.region || "Все регионы";
  const initial = (user.username || "?").charAt(0).toUpperCase();

  return (
    <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-mark">
          <Package size={22} />
        </div>
        <div className="brand-name">
          PVZ<span>MONITOR</span>
        </div>
      </div>

      <div className="workspace-label">РАБОЧЕЕ ПРОСТРАНСТВО</div>

      <div className="workspace-select">
        <div className="workspace-avatar">{initial}</div>
        <div className="workspace-text">
          <strong>{region}</strong>
          <span>{ROLE_LABELS[user.role] || user.role}</span>
        </div>
      </div>

      <div className="nav-caption">МЕНЮ</div>

      <nav className="sidebar-nav">
        {visibleItems.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              className={`nav-item ${page === item.id ? "active" : ""}`}
              onClick={() => onNavigate(item.id)}
            >
              <Icon size={19} />
              <span>{item.label}</span>
              {page === item.id && <span className="active-dot" />}
            </button>
          );
        })}
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-help">
          <div className="help-icon">
            <Activity size={18} />
          </div>
          <div>
            <strong>API подключён</strong>
            <span>Данные загружаются с сервера</span>
          </div>
        </div>

        <div className="sidebar-user">
          <div className="user-avatar">{initial}</div>
          <div className="user-info">
            <strong>{user.username}</strong>
            <span>{ROLE_LABELS[user.role] || user.role}</span>
          </div>
          <button
            type="button"
            className="sidebar-logout"
            onClick={onLogout}
            aria-label="Выйти"
            title="Выйти"
          >
            <LogOut size={17} />
          </button>
        </div>
      </div>
    </aside>
  );
}
