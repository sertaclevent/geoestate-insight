import { useCallback, useEffect, useMemo, useState } from "react";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import api from "./api";

const initialFilters = {
  city: "",
  district: "",
  property_type: "",
  rooms: "",
  min_price: "",
  max_price: "",
  min_sqm: "",
  max_sqm: ""
};

const initialSuperuserCredentials = {
  username: "",
  password: ""
};

const initialEntryForm = {
  title: "",
  description: "",
  city: "",
  district: "",
  address: "",
  latitude: "",
  longitude: "",
  property_type: "apartment",
  rooms: "",
  area_sqm: "",
  price_eur: ""
};

const propertyTypeOptions = [
  { value: "apartment", label: "Apartment" },
  { value: "house", label: "House" },
  { value: "villa", label: "Villa" }
];

const currencyFormatter = new Intl.NumberFormat("de-DE", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0
});

const numberFormatter = new Intl.NumberFormat("de-DE");
const defaultMapCenter = [52.52, 13.405];
const defaultMarkerIcon = L.divIcon({
  className: "map-marker marker-default",
  iconSize: [14, 14],
  iconAnchor: [7, 7],
  popupAnchor: [0, -8]
});
const opportunityMarkerIcon = L.divIcon({
  className: "map-marker marker-opportunity",
  iconSize: [16, 16],
  iconAnchor: [8, 8],
  popupAnchor: [0, -8]
});

function buildQuery(filters) {
  const query = {};
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "") {
      query[key] = value;
    }
  });
  return query;
}

function getPosition(item) {
  const lat = Number(item?.latitude);
  const lng = Number(item?.longitude);
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
    return null;
  }
  return [lat, lng];
}

function formatCurrency(value) {
  if (value === null || value === undefined) return "N/A";
  return currencyFormatter.format(Number(value));
}

function formatNumber(value) {
  if (value === null || value === undefined) return "N/A";
  return numberFormatter.format(Number(value));
}

function formatPercent(value) {
  if (value === null || value === undefined) return "N/A";
  return `${Number(value).toFixed(2)}%`;
}

function buildAuthHeader(token) {
  return { Authorization: `Token ${token}` };
}

function extractApiErrorMessage(data, fallbackMessage) {
  if (!data) return fallbackMessage;
  if (typeof data.detail === "string") return data.detail;
  if (typeof data === "string") return data;
  const firstKey = Object.keys(data)[0];
  if (!firstKey) return fallbackMessage;
  const firstValue = data[firstKey];
  if (Array.isArray(firstValue) && firstValue.length > 0) {
    return `${firstKey}: ${firstValue[0]}`;
  }
  if (typeof firstValue === "string") {
    return `${firstKey}: ${firstValue}`;
  }
  return fallbackMessage;
}

function MapRecenter({ center }) {
  const map = useMap();

  useEffect(() => {
    if (!Array.isArray(center) || center.length !== 2) {
      return;
    }
    const [lat, lng] = center;
    if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
      return;
    }
    map.setView(center, map.getZoom(), { animate: false });
  }, [center?.[0], center?.[1], map]);

  return null;
}

export default function App() {
  const [viewMode, setViewMode] = useState("dashboard");
  const [filters, setFilters] = useState(initialFilters);
  const [draftFilters, setDraftFilters] = useState(initialFilters);
  const [properties, setProperties] = useState([]);
  const [selectedPropertyId, setSelectedPropertyId] = useState(null);
  const [selectedProperty, setSelectedProperty] = useState(null);
  const [stats, setStats] = useState(null);
  const [valuation, setValuation] = useState(null);
  const [opportunities, setOpportunities] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [allProperties, setAllProperties] = useState([]);
  const [superuserCredentials, setSuperuserCredentials] = useState(
    initialSuperuserCredentials
  );
  const [superuserToken, setSuperuserToken] = useState(
    () => localStorage.getItem("superuser_token") || ""
  );
  const [superuserName, setSuperuserName] = useState(
    () => localStorage.getItem("superuser_name") || ""
  );
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");
  const [entryForm, setEntryForm] = useState(initialEntryForm);
  const [entryLoading, setEntryLoading] = useState(false);
  const [entryMessage, setEntryMessage] = useState({ type: "", text: "" });

  const filteredDistrictOptions = useMemo(() => {
    const city = draftFilters.city;
    const source = city
      ? allProperties.filter((item) => item.city === city)
      : allProperties;
    return [...new Set(source.map((item) => item.district))].sort();
  }, [allProperties, draftFilters.city]);

  const cityOptions = useMemo(
    () => [...new Set(allProperties.map((item) => item.city))].sort(),
    [allProperties]
  );
  const opportunityIdSet = useMemo(
    () => new Set(opportunities.map((item) => item.id)),
    [opportunities]
  );

  const mapCenter = useMemo(() => {
    const selectedPosition = getPosition(selectedProperty);
    if (selectedPosition) {
      return selectedPosition;
    }
    for (const item of properties) {
      const position = getPosition(item);
      if (position) {
        return position;
      }
    }
    return defaultMapCenter;
  }, [properties, selectedProperty]);

  const fetchAllProperties = useCallback(async () => {
    try {
      const response = await api.get("/properties/");
      setAllProperties(response.data);
    } catch {
      setAllProperties([]);
    }
  }, []);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const query = buildQuery(filters);
      const [propertyRes, statsRes, opportunitiesRes] = await Promise.all([
        api.get("/properties/", { params: query }),
        api.get("/statistics/", { params: query }),
        api.get("/opportunities/", { params: { ...query, limit: 50 } })
      ]);

      setProperties(propertyRes.data);
      setStats(statsRes.data);
      setOpportunities(opportunitiesRes.data.results || []);

      if (
        selectedPropertyId &&
        !propertyRes.data.some((item) => item.id === selectedPropertyId)
      ) {
        setSelectedPropertyId(null);
        setSelectedProperty(null);
        setValuation(null);
      }
    } catch {
      setError("Failed to load property data.");
      setOpportunities([]);
    } finally {
      setLoading(false);
    }
  }, [filters, selectedPropertyId]);

  const fetchPropertyDetail = useCallback(async () => {
    if (!selectedPropertyId) return;
    try {
      const response = await api.get(`/properties/${selectedPropertyId}/`);
      setSelectedProperty(response.data);
    } catch {
      setSelectedProperty(null);
    }
  }, [selectedPropertyId]);

  const fetchValuation = useCallback(async () => {
    if (!selectedProperty) return;
    try {
      const response = await api.post("/valuation/", {
        city: selectedProperty.city,
        district: selectedProperty.district,
        property_type: selectedProperty.property_type,
        area_sqm: selectedProperty.area_sqm
      });
      setValuation(response.data);
    } catch {
      setValuation(null);
    }
  }, [selectedProperty]);

  useEffect(() => {
    fetchAllProperties();
  }, [fetchAllProperties]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    fetchPropertyDetail();
  }, [fetchPropertyDetail]);

  useEffect(() => {
    fetchValuation();
  }, [fetchValuation]);

  function handleDraftFilterChange(event) {
    const { name, value } = event.target;
    setDraftFilters((prev) => {
      const next = { ...prev, [name]: value };
      if (name === "city") {
        next.district = "";
      }
      return next;
    });
  }

  function applyFilters() {
    setFilters(draftFilters);
  }

  function resetFilters() {
    setDraftFilters(initialFilters);
    setFilters(initialFilters);
  }

  function onSuperuserCredentialsChange(event) {
    const { name, value } = event.target;
    setSuperuserCredentials((prev) => ({ ...prev, [name]: value }));
  }

  async function loginSuperuser(event) {
    event.preventDefault();
    setAuthLoading(true);
    setAuthError("");
    setEntryMessage({ type: "", text: "" });
    try {
      const response = await api.post("/auth/superuser-login/", superuserCredentials);
      const token = response.data.token;
      const username = response.data.username;
      setSuperuserToken(token);
      setSuperuserName(username);
      localStorage.setItem("superuser_token", token);
      localStorage.setItem("superuser_name", username);
      setSuperuserCredentials(initialSuperuserCredentials);
    } catch (requestError) {
      const detail = extractApiErrorMessage(
        requestError?.response?.data,
        "Superuser authentication failed."
      );
      setAuthError(detail);
    } finally {
      setAuthLoading(false);
    }
  }

  async function logoutSuperuser() {
    if (superuserToken) {
      try {
        await api.post(
          "/auth/superuser-logout/",
          {},
          { headers: buildAuthHeader(superuserToken) }
        );
      } catch {
        // Token may already be invalid. Local cleanup is enough.
      }
    }

    setSuperuserToken("");
    setSuperuserName("");
    localStorage.removeItem("superuser_token");
    localStorage.removeItem("superuser_name");
    setAuthError("");
  }

  function onEntryFormChange(event) {
    const { name, value } = event.target;
    setEntryForm((prev) => ({ ...prev, [name]: value }));
  }

  async function createProperty(event) {
    event.preventDefault();
    if (!superuserToken) {
      setEntryMessage({
        type: "error",
        text: "Please login as superuser first."
      });
      return;
    }

    setEntryLoading(true);
    setEntryMessage({ type: "", text: "" });

    try {
      const payload = {
        ...entryForm,
        rooms: Number(entryForm.rooms)
      };

      const response = await api.post("/admin/properties/", payload, {
        headers: buildAuthHeader(superuserToken)
      });

      setEntryMessage({
        type: "success",
        text: `Property created successfully (ID: ${response.data.id}).`
      });
      setEntryForm(initialEntryForm);
      await Promise.all([fetchAllProperties(), fetchData()]);
    } catch (requestError) {
      const statusCode = requestError?.response?.status;
      const detail = extractApiErrorMessage(
        requestError?.response?.data,
        "Could not create property."
      );
      if (statusCode === 401 || statusCode === 403) {
        await logoutSuperuser();
      }
      setEntryMessage({
        type: "error",
        text: detail
      });
    } finally {
      setEntryLoading(false);
    }
  }

  function switchView(mode) {
    setViewMode(mode);
    setEntryMessage({ type: "", text: "" });
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>GeoEstate Insight</h1>
          <p>Map-based residential property analysis dashboard</p>
        </div>
        <div className="topbar-actions">
          <button
            className={`view-toggle ${viewMode === "dashboard" ? "is-active" : ""}`}
            onClick={() => switchView("dashboard")}
          >
            Dashboard
          </button>
          <button
            className={`view-toggle ${viewMode === "entry" ? "is-active" : ""}`}
            onClick={() => switchView("entry")}
          >
            Superuser Data Entry
          </button>
        </div>
      </header>

      {viewMode === "dashboard" && (
        <main className="dashboard-grid">
          <section className="panel panel-left">
            <h2>Filters</h2>

            <div className="field">
              <label htmlFor="city">City</label>
              <select
                id="city"
                name="city"
                value={draftFilters.city}
                onChange={handleDraftFilterChange}
              >
                <option value="">All Cities</option>
                {cityOptions.map((city) => (
                  <option key={city} value={city}>
                    {city}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label htmlFor="district">District</label>
              <select
                id="district"
                name="district"
                value={draftFilters.district}
                onChange={handleDraftFilterChange}
              >
                <option value="">All Districts</option>
                {filteredDistrictOptions.map((district) => (
                  <option key={district} value={district}>
                    {district}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label htmlFor="property_type">Property Type</label>
              <select
                id="property_type"
                name="property_type"
                value={draftFilters.property_type}
                onChange={handleDraftFilterChange}
              >
                <option value="">All Types</option>
                {propertyTypeOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label htmlFor="rooms">Rooms</label>
              <input
                id="rooms"
                type="number"
                min="1"
                name="rooms"
                value={draftFilters.rooms}
                onChange={handleDraftFilterChange}
                placeholder="e.g. 3"
              />
            </div>

            <div className="field-row">
              <div className="field">
                <label htmlFor="min_price">Min Price (EUR)</label>
                <input
                  id="min_price"
                  type="number"
                  min="0"
                  name="min_price"
                  value={draftFilters.min_price}
                  onChange={handleDraftFilterChange}
                />
              </div>
              <div className="field">
                <label htmlFor="max_price">Max Price (EUR)</label>
                <input
                  id="max_price"
                  type="number"
                  min="0"
                  name="max_price"
                  value={draftFilters.max_price}
                  onChange={handleDraftFilterChange}
                />
              </div>
            </div>

            <div className="field-row">
              <div className="field">
                <label htmlFor="min_sqm">Min Size (m2)</label>
                <input
                  id="min_sqm"
                  type="number"
                  min="0"
                  name="min_sqm"
                  value={draftFilters.min_sqm}
                  onChange={handleDraftFilterChange}
                />
              </div>
              <div className="field">
                <label htmlFor="max_sqm">Max Size (m2)</label>
                <input
                  id="max_sqm"
                  type="number"
                  min="0"
                  name="max_sqm"
                  value={draftFilters.max_sqm}
                  onChange={handleDraftFilterChange}
                />
              </div>
            </div>

            <div className="actions">
              <button className="btn-primary" onClick={applyFilters}>
                Apply
              </button>
              <button className="btn-secondary" onClick={resetFilters}>
                Reset
              </button>
            </div>
          </section>

          <section className="panel panel-map">
            <div className="panel-heading">
              <h2>Map</h2>
              <span>
                {loading
                  ? "Loading..."
                  : `${properties.length} results / ${opportunities.length} opportunities`}
              </span>
            </div>
            <div className="map-legend">
              <span className="legend-item">
                <span className="legend-dot legend-default" />
                Standard
              </span>
              <span className="legend-item">
                <span className="legend-dot legend-opportunity" />
                Buy Opportunity
              </span>
            </div>
            {error && <div className="error-box">{error}</div>}
            <MapContainer center={mapCenter} zoom={11} className="map">
              <MapRecenter center={mapCenter} />
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {properties.map((item) => {
                const position = getPosition(item);
                if (!position) return null;

                const isOpportunity = opportunityIdSet.has(item.id);
                return (
                  <Marker
                    key={item.id}
                    position={position}
                    icon={isOpportunity ? opportunityMarkerIcon : defaultMarkerIcon}
                    eventHandlers={{
                      click: () => setSelectedPropertyId(item.id)
                    }}
                  >
                    <Popup>
                      <strong>{item.title}</strong>
                      <br />
                      {item.city} / {item.district}
                      <br />
                      {formatCurrency(item.price_eur)} ({formatCurrency(item.price_per_sqm)}/m2)
                      {isOpportunity && (
                        <>
                          <br />
                          <strong>Buy Opportunity</strong>
                        </>
                      )}
                    </Popup>
                  </Marker>
                );
              })}
            </MapContainer>
          </section>

          <aside className="panel panel-right">
            <h2>Statistics</h2>
            <div className="stats-grid">
              <div className="stat-card">
                <span>Total</span>
                <strong>{formatNumber(stats?.total_properties)}</strong>
              </div>
              <div className="stat-card">
                <span>Avg Price</span>
                <strong>{formatCurrency(stats?.avg_price)}</strong>
              </div>
              <div className="stat-card">
                <span>Avg Price/m2</span>
                <strong>{formatCurrency(stats?.avg_price_per_sqm)}</strong>
              </div>
              <div className="stat-card">
                <span>Avg Area</span>
                <strong>{formatNumber(stats?.avg_area_sqm)} m2</strong>
              </div>
            </div>

            <h2>Property Detail</h2>
            {!selectedProperty && <p className="muted">Select a marker on map.</p>}
            {selectedProperty && (
              <div className="detail-box">
                <h3>{selectedProperty.title}</h3>
                <p>
                  {selectedProperty.city} / {selectedProperty.district}
                </p>
                <p>{selectedProperty.address}</p>
                <ul>
                  <li>Type: {selectedProperty.property_type}</li>
                  <li>Rooms: {selectedProperty.rooms}</li>
                  <li>Area: {formatNumber(selectedProperty.area_sqm)} m2</li>
                  <li>Price: {formatCurrency(selectedProperty.price_eur)}</li>
                  <li>Price/m2: {formatCurrency(selectedProperty.price_per_sqm)}</li>
                </ul>
              </div>
            )}

            <h2>Valuation Estimate</h2>
            {!valuation && <p className="muted">Select a property to run estimate.</p>}
            {valuation && (
              <div className="valuation-box">
                <p>
                  Estimated Value: <strong>{formatCurrency(valuation.estimated_price)}</strong>
                </p>
                <p>Benchmark Source: {valuation.benchmark_source}</p>
                <p>Samples: {formatNumber(valuation.benchmark_samples)}</p>
                <p>Benchmark Price/m2: {formatCurrency(valuation.benchmark_price_per_sqm)}</p>
              </div>
            )}

            <h2>Alim Icin Mantikli Mulkler</h2>
            {opportunities.length === 0 && (
              <p className="muted">
                Mevcut filtrelerde estimated value &gt; asking price kosulunu saglayan kayit yok.
              </p>
            )}
            {opportunities.length > 0 && (
              <div className="opportunity-table-wrap">
                <table className="opportunity-table">
                  <thead>
                    <tr>
                      <th>Property</th>
                      <th>Ask</th>
                      <th>Estimated</th>
                      <th>Upside</th>
                    </tr>
                  </thead>
                  <tbody>
                    {opportunities.map((row) => (
                      <tr key={row.id} onClick={() => setSelectedPropertyId(row.id)}>
                        <td>
                          <strong>{row.title}</strong>
                          <div className="table-meta">
                            {row.city} / {row.district}
                          </div>
                        </td>
                        <td>{formatCurrency(row.price_eur)}</td>
                        <td>{formatCurrency(row.estimated_price)}</td>
                        <td className="upside-cell">
                          {formatCurrency(row.upside_amount)}
                          <div className="table-meta">{formatPercent(row.upside_percent)}</div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </aside>
        </main>
      )}

      {viewMode === "entry" && (
        <main className="entry-grid">
          <section className="panel entry-panel">
            <h2>Superuser Session</h2>
            {!superuserToken && (
              <form className="auth-form" onSubmit={loginSuperuser}>
                <div className="field">
                  <label htmlFor="su-username">Username</label>
                  <input
                    id="su-username"
                    name="username"
                    value={superuserCredentials.username}
                    onChange={onSuperuserCredentialsChange}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="su-password">Password</label>
                  <input
                    id="su-password"
                    type="password"
                    name="password"
                    value={superuserCredentials.password}
                    onChange={onSuperuserCredentialsChange}
                    required
                  />
                </div>
                {authError && <div className="status-box status-error">{authError}</div>}
                <button className="btn-primary" disabled={authLoading} type="submit">
                  {authLoading ? "Signing in..." : "Login as Superuser"}
                </button>
              </form>
            )}
            {superuserToken && (
              <div className="session-box">
                <p>
                  Authenticated as <strong>{superuserName || "superuser"}</strong>
                </p>
                <button className="btn-danger" onClick={logoutSuperuser} type="button">
                  Logout
                </button>
              </div>
            )}
          </section>

          <section className="panel entry-panel">
            <h2>Property Data Entry</h2>
            <p className="muted">
              This form writes directly to your property dataset. Only superusers can submit.
            </p>
            <form className="entry-form" onSubmit={createProperty}>
              <div className="field">
                <label htmlFor="title">Title</label>
                <input
                  id="title"
                  name="title"
                  value={entryForm.title}
                  onChange={onEntryFormChange}
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="description">Description</label>
                <textarea
                  id="description"
                  name="description"
                  value={entryForm.description}
                  onChange={onEntryFormChange}
                  rows="4"
                />
              </div>

              <div className="field-pair">
                <div className="field">
                  <label htmlFor="city-entry">City</label>
                  <input
                    id="city-entry"
                    name="city"
                    value={entryForm.city}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="district-entry">District</label>
                  <input
                    id="district-entry"
                    name="district"
                    value={entryForm.district}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
              </div>

              <div className="field">
                <label htmlFor="address-entry">Address</label>
                <input
                  id="address-entry"
                  name="address"
                  value={entryForm.address}
                  onChange={onEntryFormChange}
                  required
                />
              </div>

              <div className="field-pair">
                <div className="field">
                  <label htmlFor="latitude-entry">Latitude</label>
                  <input
                    id="latitude-entry"
                    type="number"
                    step="0.000001"
                    name="latitude"
                    value={entryForm.latitude}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="longitude-entry">Longitude</label>
                  <input
                    id="longitude-entry"
                    type="number"
                    step="0.000001"
                    name="longitude"
                    value={entryForm.longitude}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
              </div>

              <div className="field-pair">
                <div className="field">
                  <label htmlFor="property-type-entry">Property Type</label>
                  <select
                    id="property-type-entry"
                    name="property_type"
                    value={entryForm.property_type}
                    onChange={onEntryFormChange}
                    required
                  >
                    {propertyTypeOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="rooms-entry">Rooms</label>
                  <input
                    id="rooms-entry"
                    type="number"
                    min="1"
                    name="rooms"
                    value={entryForm.rooms}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
              </div>

              <div className="field-pair">
                <div className="field">
                  <label htmlFor="area-entry">Area (m2)</label>
                  <input
                    id="area-entry"
                    type="number"
                    min="1"
                    step="0.01"
                    name="area_sqm"
                    value={entryForm.area_sqm}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="price-entry">Price (EUR)</label>
                  <input
                    id="price-entry"
                    type="number"
                    min="1"
                    step="0.01"
                    name="price_eur"
                    value={entryForm.price_eur}
                    onChange={onEntryFormChange}
                    required
                  />
                </div>
              </div>

              {entryMessage.text && (
                <div
                  className={`status-box ${
                    entryMessage.type === "success" ? "status-success" : "status-error"
                  }`}
                >
                  {entryMessage.text}
                </div>
              )}

              <button
                className="btn-primary"
                disabled={!superuserToken || entryLoading}
                type="submit"
              >
                {entryLoading ? "Saving..." : "Create Property"}
              </button>
            </form>
          </section>
        </main>
      )}
    </div>
  );
}
