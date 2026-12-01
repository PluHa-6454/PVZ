import { apiDownload, apiRequest } from "./client";

export const loginRequest = (username, password) =>
  apiRequest("/auth/login", {
    method: "POST",
    body: { username, password },
  });

export const logoutRequest = () =>
  apiRequest("/auth/logout", { method: "POST" });

export const fetchMe = () => apiRequest("/auth/me");

export const fetchPvz = (params) => apiRequest("/pvz", { params });

export const fetchOperations = (params) =>
  apiRequest("/operations", { params });

export const createOperation = (payload) =>
  apiRequest("/operations", { method: "POST", body: payload });

export const fetchHeatmap = (params) =>
  apiRequest("/reports/load/heatmap", { params });

export const fetchFinance = (params) =>
  apiRequest("/finance/efficiency", { params });

export const fetchZones = (params) =>
  apiRequest("/pvz/zones", { params });

export const analyzeZones = (payload) =>
  apiRequest("/pvz/zones/analyze", { method: "POST", body: payload });

export const downloadZonesExport = (params) =>
  apiDownload("/pvz/zones/export", params);
