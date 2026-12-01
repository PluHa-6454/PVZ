import { Bell, ChevronDown, Menu, Search } from "lucide-react";

import { ROLE_LABELS } from "../auth/roles";

export default function Topbar({
  user,
  pageTitle,
  search,
  onSearch,
  onOpenMenu,
  onNotify,
}) {
  const initial = (user.username || "?").charAt(0).toUpperCase();

  return (
    <header className="topbar">
      <button
        className="mobile-menu-button"
        onClick={onOpenMenu}
        aria-label="Открыть меню"
      >
        <Menu size={21} />
      </button>

      <div className="breadcrumb">
        Панель управления
        <span>/</span>
        <strong>{pageTitle}</strong>
      </div>

      <div className="topbar-actions">
        {onSearch && (
          <div className="header-search">
            <Search size={17} />
            <input
              value={search}
              onChange={(event) => onSearch(event.target.value)}
              placeholder="Поиск операций..."
            />
          </div>
        )}

        <button
          className="icon-button notification-button"
          onClick={onNotify}
          aria-label="Уведомления"
        >
          <Bell size={19} />
        </button>

        <div className="topbar-divider" />

        <div className="profile">
          <div className="profile-avatar">{initial}</div>
          <div className="profile-info">
            <strong>{user.username}</strong>
            <span>{ROLE_LABELS[user.role] || user.role}</span>
          </div>
          <ChevronDown size={16} />
        </div>
      </div>
    </header>
  );
}
