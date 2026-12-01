import { useEffect, useMemo, useState } from "react";
import {
  CircleMarker,
  Circle,
  MapContainer,
  Polyline,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";
import {
  AlertTriangle,
  Download,
  MapPin,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

import {
  analyzeZones,
  downloadZonesExport,
  fetchZones,
} from "../api/endpoints";
import { useAuth } from "../auth/context";
import { canAnalyzeZones } from "../auth/roles";
import { EmptyState, ErrorState, LoadingState } from "../components/StatePanel";
import { downloadBlob } from "../utils/csv";
import { formatNumber } from "../utils/format";

const DEFAULT_CENTER = [55.76, 37.62];
const REGION_COLORS = {
  Москва: "#5979e8",
  "Санкт-Петербург": "#8b5cf6",
};

function regionColor(region) {
  return REGION_COLORS[region] || "#0f9d8a";
}

function FitBounds({ points }) {
  const map = useMap();

  useEffect(() => {
    if (!points.length) return;
    if (points.length === 1) {
      map.setView(points[0], 13);
      return;
    }
    map.fitBounds(points, { padding: [40, 40], maxZoom: 14 });
  }, [map, points]);

  return null;
}

function ResizeMap() {
  const map = useMap();

  useEffect(() => {
    const invalidate = () => map.invalidateSize();
    invalidate();
    const timer = window.setTimeout(invalidate, 250);
    window.addEventListener("resize", invalidate);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("resize", invalidate);
    };
  }, [map]);

  return null;
}

export default function ZonesMapPage({ onToast }) {
  const { user } = useAuth();
  const canAnalyze = canAnalyzeZones(user.role);

  const [zones, setZones] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  const [analysis, setAnalysis] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [mapView, setMapView] = useState("Москва");

  useEffect(() => {
    let active = true;

    fetchZones()
      .then((response) => {
        if (active) setZones(response);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  const completeZones = useMemo(() => zones?.items || [], [zones]);
  const incompleteZones = useMemo(() => zones?.incomplete || [], [zones]);

  const points = useMemo(
    () =>
      completeZones
        .filter((zone) => zone.lat !== null && zone.lon !== null)
        .map((zone) => [zone.lat, zone.lon]),
    [completeZones]
  );

  const focusPoints = useMemo(() => {
    if (mapView === "all") return points;
    return completeZones
      .filter(
        (zone) =>
          zone.region === mapView && zone.lat !== null && zone.lon !== null
      )
      .map((zone) => [zone.lat, zone.lon]);
  }, [mapView, points, completeZones]);

  const zoneNameById = useMemo(() => {
    const map = new Map();
    (analysis?.zones || []).forEach((zone) => map.set(zone.pvz_id, zone.name));
    return map;
  }, [analysis]);

  const unprofitableIds = useMemo(
    () => new Set((analysis?.unprofitable || []).map((item) => item.pvz_id)),
    [analysis]
  );

  const coordsById = useMemo(() => {
    const map = new Map();
    (analysis?.zones || []).forEach((zone) => map.set(zone.pvz_id, zone));
    return map;
  }, [analysis]);

  const overlapPairs = useMemo(() => {
    if (!analysis) return [];
    return (analysis.pairs || [])
      .filter((pair) => pair.above_threshold)
      .map((pair) => {
        const first = coordsById.get(pair.pvz_a);
        const second = coordsById.get(pair.pvz_b);
        if (!first || !second) return null;
        if (first.lat === null || second.lat === null) return null;
        return {
          ...pair,
          positions: [
            [first.lat, first.lon],
            [second.lat, second.lon],
          ],
        };
      })
      .filter(Boolean);
  }, [analysis, coordsById]);

  async function runAnalysis() {
    setAnalyzing(true);
    try {
      const response = await analyzeZones({ threshold: 0.3, k: 3 });
      setAnalysis(response);
      onToast("Анализ пересечений зон выполнен");
    } catch (requestError) {
      onToast(requestError.message || "Не удалось выполнить анализ", "error");
    } finally {
      setAnalyzing(false);
    }
  }

  async function exportZones() {
    setExporting(true);
    try {
      const blob = await downloadZonesExport({ format: "csv" });
      downloadBlob("pvz-zones.csv", blob);
      onToast("Гео-отчёт экспортирован");
    } catch (requestError) {
      onToast(requestError.message || "Не удалось экспортировать отчёт", "error");
    } finally {
      setExporting(false);
    }
  }

  function reload() {
    setLoading(true);
    setError("");
    setReloadKey((value) => value + 1);
  }

  if (loading) return <LoadingState label="Загружаем зоны обслуживания..." />;

  if (error) {
    return <ErrorState message={error} onRetry={reload} />;
  }

  if (!zones) return <EmptyState message="Нет данных о зонах" />;

  return (
    <>
      <div className="map-layout">
        <section className="panel map-panel">
          <div className="panel-heading">
            <div>
              <h2>Карта зон обслуживания</h2>
              <p>
                {completeZones.length} ПВЗ с геоданными
                {incompleteZones.length > 0
                  ? ` · ${incompleteZones.length} без координат`
                  : ""}
              </p>
            </div>

            <div className="table-actions">
              <button
                type="button"
                className="secondary-button"
                onClick={reload}
              >
                <RefreshCw size={16} />
                Обновить
              </button>
              <button
                type="button"
                className="secondary-button"
                onClick={exportZones}
                disabled={exporting}
              >
                <Download size={16} />
                {exporting ? "Экспортируем..." : "Экспорт"}
              </button>
            </div>
          </div>

          <div className="map-container">
            <MapContainer
              center={DEFAULT_CENTER}
              zoom={10}
              scrollWheelZoom
              className="leaflet-map"
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              <FitBounds points={focusPoints} />
              <ResizeMap />

              {completeZones.map((zone) => {
                const color = regionColor(zone.region);

                return (
                  <Circle
                    key={`circle-${zone.pvz_id}`}
                    center={[zone.lat, zone.lon]}
                    radius={zone.radius_m || 0}
                    pathOptions={{
                      color,
                      fillColor: color,
                      fillOpacity: 0.1,
                      weight: 1,
                    }}
                  />
                );
              })}

              {completeZones.map((zone) => {
                const color = regionColor(zone.region);
                const unprofitable = unprofitableIds.has(zone.pvz_id);

                return (
                  <CircleMarker
                    key={`marker-${zone.pvz_id}`}
                    center={[zone.lat, zone.lon]}
                    radius={9}
                    pathOptions={{
                      color: "#ffffff",
                      weight: 2,
                      fillColor: unprofitable ? "#e5484d" : color,
                      fillOpacity: 1,
                    }}
                  >
                    <Tooltip direction="top" offset={[0, -8]}>
                      {zone.name}
                    </Tooltip>
                    <Popup>
                      <div className="map-popup">
                        <strong>{zone.name}</strong>
                        <span>{zone.address || zone.region}</span>
                        <span>
                          Радиус: {formatNumber(zone.radius_m)} м
                        </span>
                        {unprofitable && (
                          <span className="map-popup-warning">
                            Невыгодная локация по результатам анализа
                          </span>
                        )}
                      </div>
                    </Popup>
                  </CircleMarker>
                );
              })}

              {overlapPairs.map((pair) => (
                <Polyline
                  key={`pair-${pair.pvz_a}-${pair.pvz_b}`}
                  positions={pair.positions}
                  pathOptions={{
                    color: "#e5484d",
                    weight: 2,
                    dashArray: "6 6",
                    opacity: 0.8,
                  }}
                >
                  <Tooltip sticky>
                    {pair.pvz_a_name} ↔ {pair.pvz_b_name}: пересечение{" "}
                    {Math.round(pair.overlap_share * 100)}%
                  </Tooltip>
                </Polyline>
              ))}
            </MapContainer>

            <div className="map-views">
              {[
                { id: "all", label: "Все" },
                { id: "Москва", label: "Москва" },
                { id: "Санкт-Петербург", label: "Санкт-Петербург" },
              ].map((view) => (
                <button
                  key={view.id}
                  type="button"
                  className={mapView === view.id ? "active" : ""}
                  onClick={() => setMapView(view.id)}
                >
                  {view.label}
                </button>
              ))}
            </div>

            <div className="map-legend">
              {Object.entries(REGION_COLORS).map(([region, color]) => (
                <span key={region}>
                  <i style={{ background: color }} />
                  {region}
                </span>
              ))}
              <span>
                <i style={{ background: "#e5484d" }} />
                Невыгодная локация
              </span>
            </div>
          </div>

          <div className="map-caption">
            <MapPin size={16} />
            Радиусы зон показаны в метрах. Для детального просмотра выберите
            город. Данные получены из UC5 «Карта зон».
          </div>
        </section>

        <aside className="panel zone-side">
          <div className="panel-heading">
            <div>
              <h2>Пункты выдачи</h2>
              <p>Зоны и геоданные</p>
            </div>
          </div>

          <div className="zone-list">
            {completeZones.map((zone) => (
              <div className="zone-row" key={zone.pvz_id}>
                <i
                  className="zone-dot"
                  style={{ background: regionColor(zone.region) }}
                />
                <div>
                  <strong>{zone.name}</strong>
                  <span>{zone.address || zone.region}</span>
                </div>
                <span className="zone-radius">
                  {formatNumber(zone.radius_m)} м
                </span>
              </div>
            ))}
          </div>

          {incompleteZones.length > 0 && (
            <div className="zone-incomplete">
              <div className="zone-incomplete-title">
                <AlertTriangle size={16} />
                Неполные геоданные
              </div>
              {incompleteZones.map((zone) => (
                <div className="zone-incomplete-row" key={zone.pvz_id}>
                  <strong>{zone.name}</strong>
                  <span>
                    Не хватает: {(zone.missing_fields || []).join(", ") || "—"}
                  </span>
                </div>
              ))}
            </div>
          )}
        </aside>
      </div>

      <section className="panel analysis-panel">
        <div className="panel-heading">
          <div>
            <h2>Анализ пересечений зон</h2>
            <p>
              Порог пересечения 30%, кластер — 3 и более пересекающихся зон
            </p>
          </div>

          {canAnalyze ? (
            <button
              type="button"
              className="primary-button"
              onClick={runAnalysis}
              disabled={analyzing}
            >
              <ShieldCheck size={17} />
              {analyzing ? "Анализируем..." : "Выполнить анализ"}
            </button>
          ) : (
            <span className="permission-note">
              Доступно только геоаналитику
            </span>
          )}
        </div>

        {!analysis && (
          <div className="data-state data-state-empty">
            {canAnalyze
              ? "Нажмите «Выполнить анализ», чтобы рассчитать пересечения и кластеры."
              : "Запустить анализ пересечений может пользователь с ролью «Геоаналитик»."}
          </div>
        )}

        {analysis && (
          <>
            <div className="analysis-summary">
              <div>
                <span>Пересекающихся пар</span>
                <strong>{overlapPairs.length}</strong>
              </div>
              <div>
                <span>Кластеров</span>
                <strong>{(analysis.clusters || []).length}</strong>
              </div>
              <div>
                <span>Невыгодных локаций</span>
                <strong>{(analysis.unprofitable || []).length}</strong>
              </div>
              <div>
                <span>Неполных зон</span>
                <strong>{(analysis.incomplete || []).length}</strong>
              </div>
            </div>

            {(analysis.unprofitable || []).length > 0 && (
              <div className="analysis-grid">
                <div className="analysis-block">
                  <h3>Невыгодные локации</h3>
                  {(analysis.unprofitable || []).map((item) => (
                    <div className="analysis-row" key={item.pvz_id}>
                      <div>
                        <strong>{item.pvz_name}</strong>
                        <span>{item.recommendation}</span>
                      </div>
                      <span className="status-warning">
                        пересечений: {item.overlaps_count}
                      </span>
                    </div>
                  ))}
                </div>

                <div className="analysis-block">
                  <h3>Кластеры</h3>
                  {(analysis.clusters || []).map((cluster) => (
                    <div className="analysis-row" key={cluster.cluster_id}>
                      <div>
                        <strong>Кластер #{cluster.cluster_id}</strong>
                        <span>
                          ПВЗ:{" "}
                          {cluster.pvz_ids
                            .map((pvzId) =>
                              (zoneNameById.get(pvzId) || `ПВЗ ${pvzId}`)
                                .replace(/^ПВЗ\s+/, "")
                            )
                            .join(", ")}{" "}
                          · пересечений: {cluster.overlap_count}
                        </span>
                      </div>
                      <span
                        className={
                          cluster.unprofitable ? "status-warning" : "status-success"
                        }
                      >
                        {cluster.unprofitable ? "Невыгодный" : "Норма"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {overlapPairs.length > 0 && (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ПВЗ A</th>
                      <th>ПВЗ B</th>
                      <th>Расстояние, м</th>
                      <th>Доля пересечения</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overlapPairs.map((pair) => (
                      <tr key={`${pair.pvz_a}-${pair.pvz_b}`}>
                        <td className="id-cell">{pair.pvz_a_name}</td>
                        <td className="id-cell">{pair.pvz_b_name}</td>
                        <td>{formatNumber(pair.distance_m)}</td>
                        <td>{Math.round(pair.overlap_share * 100)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {(analysis.messages || []).length > 0 && (
              <div className="report-messages">
                <AlertTriangle size={18} />
                <div>
                  <strong>Сообщения анализа</strong>
                  <ul>
                    {analysis.messages.map((message, index) => (
                      <li key={index}>{message}</li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </>
        )}
      </section>
    </>
  );
}
