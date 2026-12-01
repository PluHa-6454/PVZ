const TOKEN_KEY = "pvz-monitor-token-v1";

const API_BASE = (import.meta.env.VITE_API_BASE || "/api/v1").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, { status = 0, code = null, details = null, correlationId = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.correlationId = correlationId;
  }
}

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    localStorage.setItem(TOKEN_KEY, token);
  } catch {
    // localStorage может быть недоступен — работаем без сохранения.
  }
}

export function clearToken() {
  try {
    localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore
  }
}

function buildUrl(path, params) {
  const search = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") return;
    search.set(key, String(value));
  });
  const query = search.toString();
  return `${API_BASE}${path}${query ? `?${query}` : ""}`;
}

function handleUnauthorized(token) {
  if (!token || getToken() !== token) return;
  clearToken();
  window.dispatchEvent(new Event("pvz:unauthorized"));
}

async function parseError(response) {
  let payload = null;
  try {
    const type = response.headers.get("content-type") || "";
    payload = type.includes("application/json") ? await response.json() : null;
  } catch {
    // Тело ответа не JSON — сообщение сформируем по статусу.
  }
  const error = payload && typeof payload === "object" ? payload.error : null;
  return new ApiError(
    error?.message || `Ошибка запроса (${response.status})`,
    {
      status: response.status,
      code: error?.code ?? null,
      details: error?.details ?? null,
      correlationId: error?.correlation_id ?? null,
    }
  );
}

export async function apiRequest(path, { method = "GET", body, params, signal } = {}) {
  const headers = { Accept: "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const init = { method, headers, signal };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(buildUrl(path, params), init);
  } catch (error) {
    if (error?.name === "AbortError") throw error;
    throw new ApiError(
      "Не удалось связаться с сервером. Проверьте, что бэкенд запущен.",
      { status: 0 }
    );
  }

  if (response.status === 401) handleUnauthorized(token);

  if (response.status === 204) return null;

  if (!response.ok) {
    throw await parseError(response);
  }

  const type = response.headers.get("content-type") || "";
  if (!type.includes("application/json")) return response.text();
  return response.json();
}

export async function apiDownload(path, params) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(buildUrl(path, params), { headers });
  } catch {
    throw new ApiError("Не удалось связаться с сервером", { status: 0 });
  }

  if (response.status === 401) handleUnauthorized(token);
  if (!response.ok) throw await parseError(response);
  return response.blob();
}
