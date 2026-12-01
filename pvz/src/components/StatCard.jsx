import { TrendingUp } from "lucide-react";

export default function StatCard({
  icon: Icon,
  label,
  value,
  change,
  tone = "blue",
}) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={20} />
      </div>

      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>

      {change && (
        <div className="stat-change">
          <TrendingUp size={14} />
          {change}
        </div>
      )}
    </div>
  );
}
