const MSK_TZ = "Europe/Moscow";

function toDate(value) {
  if (value instanceof Date) return value;
  if (!value) return null;
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/i.test(value);
  const date = new Date(hasZone ? value : `${value}Z`);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function moscowDateKey(value) {
  const date = toDate(value);
  if (!date) return "";
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: MSK_TZ,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(date);
}

export function todayKey() {
  return moscowDateKey(new Date());
}

export function shiftDateKey(key, days) {
  const [year, month, day] = key.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function defaultPeriod(days = 7) {
  const dateTo = todayKey();
  return { dateFrom: shiftDateKey(dateTo, -(days - 1)), dateTo };
}

export function formatDate(value) {
  if (!value) return "—";
  const key = String(value).includes("T") ? moscowDateKey(value) : String(value);
  const [year, month, day] = key.split("-");
  if (!year || !month || !day) return "—";
  return `${day}.${month}.${year}`;
}

export function formatShortDate(value) {
  if (!value) return "";
  const key = String(value).includes("T") ? moscowDateKey(value) : String(value);
  const [, month, day] = key.split("-");
  return `${day}.${month}`;
}

export function formatTime(value) {
  const date = toDate(value);
  if (!date) return "—";
  return new Intl.DateTimeFormat("ru-RU", {
    timeZone: MSK_TZ,
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function todayLabel() {
  return new Intl.DateTimeFormat("ru-RU", {
    timeZone: MSK_TZ,
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date());
}

export function formatMoney(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return `${new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 }).format(number)} ₽`;
}

export function formatNumber(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return new Intl.NumberFormat("ru-RU").format(number);
}

export function formatPercent(value, digits = 1) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return `${number.toFixed(digits).replace(".", ",")}%`;
}

export function lastMonths(count = 6) {
  const today = todayKey();
  const [year, month] = today.split("-").map(Number);
  const result = [];
  for (let index = count - 1; index >= 0; index -= 1) {
    const start = new Date(Date.UTC(year, month - 1 - index, 1));
    const next = new Date(Date.UTC(year, month - index, 1));
    const end = new Date(next.getTime() - 86400000);
    const rawLabel = new Intl.DateTimeFormat("ru-RU", {
      month: "short",
      timeZone: "UTC",
    }).format(start);
    const label = rawLabel.charAt(0).toUpperCase() + rawLabel.slice(1).replace(".", "");
    result.push({
      label,
      dateFrom: start.toISOString().slice(0, 10),
      dateTo: end.toISOString().slice(0, 10),
    });
  }
  return result;
}
