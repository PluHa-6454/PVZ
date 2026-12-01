export const ROLE_LABELS = {
  operator: "Оператор ПВЗ",
  pvz_admin: "Администратор ПВЗ",
  supervisor: "Супервайзер региона",
  analyst: "Операционный аналитик",
  finance: "Финансовый контролёр",
  geoanalyst: "Геоаналитик",
};

export const PAGE_ACCESS = {
  operations: ["operator", "pvz_admin", "supervisor", "analyst", "finance"],
  load: ["operator", "pvz_admin", "supervisor", "analyst", "finance"],
  finance: ["pvz_admin", "supervisor", "analyst", "finance"],
  map: ["supervisor", "analyst", "geoanalyst"],
};

export const PAGE_INFO = {
  operations: {
    title: "Операции",
    description: "Регистрация и контроль операций пунктов выдачи",
    eyebrow: "РАБОЧЕЕ МЕСТО",
  },
  load: {
    title: "Загрузка ПВЗ",
    description: "Аналитика операционной нагрузки пунктов выдачи",
    eyebrow: "АНАЛИТИКА",
  },
  finance: {
    title: "Финансы",
    description: "Финансовые показатели и эффективность пунктов выдачи",
    eyebrow: "ФИНАНСОВЫЙ АНАЛИЗ",
  },
  map: {
    title: "Карта зон",
    description: "Зоны обслуживания, пересечения и кластеры ПВЗ",
    eyebrow: "ГЕОАНАЛИТИКА",
  },
};

export function canAccessPage(role, page) {
  return (PAGE_ACCESS[page] || []).includes(role);
}

export function defaultPageForRole(role) {
  if (role === "geoanalyst") return "map";
  if (role === "finance") return "finance";
  if (role === "supervisor" || role === "analyst") return "load";
  return "operations";
}

export function canCreateOperations(role) {
  return role === "operator" || role === "pvz_admin";
}

export function canAnalyzeZones(role) {
  return role === "geoanalyst";
}
