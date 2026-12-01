import { AlertTriangle, CheckCircle2, X } from "lucide-react";

export default function Toast({ toast, onClose }) {
  if (!toast) return null;

  return (
    <div key={toast.id} className={`toast ${toast.kind}`}>
      {toast.kind === "error" ? (
        <AlertTriangle size={18} />
      ) : (
        <CheckCircle2 size={18} />
      )}
      <span>{toast.message}</span>
      <button onClick={onClose} aria-label="Закрыть">
        <X size={16} />
      </button>
    </div>
  );
}
