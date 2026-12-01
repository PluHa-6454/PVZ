import { AlertTriangle, Loader2 } from "lucide-react";

export function LoadingState({ label = "Загружаем данные..." }) {
  return (
    <div className="data-state">
      <Loader2 size={22} className="spin" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="data-state data-state-error">
      <AlertTriangle size={22} />
      <div>
        <strong>Не удалось загрузить данные</strong>
        <span>{message}</span>
      </div>
      {onRetry && (
        <button type="button" className="secondary-button" onClick={onRetry}>
          Повторить
        </button>
      )}
    </div>
  );
}

export function EmptyState({ message }) {
  return <div className="data-state data-state-empty">{message}</div>;
}
