import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com";

const STATUS_LABELS = {
  HEALTHY: "Healthy",
  SPIKE_SUSPECT: "Spike suspected",
  BREACH: "Temperature breach",
  STALE: "Connection stale"
};

function formatTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function getReadingStatus(temperature) {
  const value = Number(temperature);
  if (value < 2 || value > 8) return "OUT OF RANGE";
  return "HEALTHY";
}

function TemperatureChart({ readings }) {
  const data = [...readings]
    .filter(item => Number.isFinite(Number(item.temperature)))
    .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
    .slice(-24);

  if (data.length < 2) {
    return (
      <div className="chart-empty">
        Not enough readings yet. Send more readings to build the temperature history.
      </div>
    );
  }

  const values = data.map(item => Number(item.temperature));
  const min = Math.min(0, ...values);
  const max = Math.max(10, ...values);
  const range = Math.max(1, max - min);
  const x = index => 48 + index * (704 / (data.length - 1));
  const y = value => 220 - ((value - min) / range) * 180;
  const points = data.map((item, index) =>
    `${x(index)},${y(Number(item.temperature))}`
  ).join(" ");

  const safeTop = y(8);
  const safeBottom = y(2);

  return (
    <div className="chart-container">
      <svg viewBox="0 0 800 270" role="img"
        aria-label="Temperature history chart">
        <rect x="48" y={safeTop} width="704"
          height={Math.max(0, safeBottom - safeTop)}
          className="safe-band" />
        {[0, 2, 4, 6, 8, 10].map(value => (
          <g key={value}>
            <line x1="48" x2="752" y1={y(value)} y2={y(value)}
              className="chart-gridline" />
            <text x="36" y={y(value) + 4} textAnchor="end"
              className="chart-axis-label">{value}°</text>
          </g>
        ))}
        <line x1="48" x2="752" y1={y(8)} y2={y(8)}
          className="limit-line" />
        <line x1="48" x2="752" y1={y(2)} y2={y(2)}
          className="limit-line" />
        <polyline points={points} className="temperature-line" />
        {data.map((item, index) => (
          <circle key={`${item.timestamp}-${index}`}
            cx={x(index)} cy={y(Number(item.temperature))}
            r="4" className={
              Number(item.temperature) < 2 || Number(item.temperature) > 8
                ? "chart-dot breach-dot" : "chart-dot"
            }>
            <title>{`${item.temperature}°C · ${formatTime(item.timestamp)}`}</title>
          </circle>
        ))}
        <text x="48" y="250" className="chart-axis-label">
          {formatTime(data[0].timestamp)}
        </text>
        <text x="752" y="250" textAnchor="end" className="chart-axis-label">
          {formatTime(data[data.length - 1].timestamp)}
        </text>
      </svg>
      <div className="chart-legend">
        <span><i className="legend-safe" /> Safe range: 2–8°C</span>
        <span><i className="legend-breach" /> Out-of-range reading</span>
      </div>
    </div>
  );
}

function App() {
  const [fridges, setFridges] = useState([]);
  const [logs, setLogs] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [message, setMessage] = useState("Connecting to ColdPulse AWS services...");
  const [loading, setLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [reportDate, setReportDate] = useState(
    new Date().toISOString().slice(0, 10)
  );
  const [dailyReport, setDailyReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState("");


  async function loadData() {
    const [fridgeResponse, readingsResponse, incidentsResponse] =
      await Promise.all([
        fetch(`${API_URL}/fridges`),
        fetch(`${API_URL}/readings`),
        fetch(`${API_URL}/incidents`)
      ]);

    if (!fridgeResponse.ok || !readingsResponse.ok || !incidentsResponse.ok) {
      throw new Error("Unable to retrieve live AWS data.");
    }

    const [fridgeData, readingsData, incidentsData] = await Promise.all([
      fridgeResponse.json(),
      readingsResponse.json(),
      incidentsResponse.json()
    ]);

    setFridges(fridgeData.items || []);
    setLogs(readingsData.items || []);
    setIncidents(incidentsData.items || []);
    setLastUpdated(new Date());
    setMessage("Live data connected");
  }

  useEffect(() => {
    loadData().catch(error => setMessage(error.message));
    const timer = setInterval(() => {
      loadData().catch(error => setMessage(error.message));
    }, 10000);
    return () => clearInterval(timer);
  }, []);


  async function loadDailyReport(date = reportDate) {
    setReportLoading(true);
    setReportError("");

    try {
      const response = await fetch(
        `${API_URL}/reports/daily?date=${encodeURIComponent(date)}`
      );
      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || `Report API error: ${response.status}`);
      }

      setDailyReport(result);
    } catch (error) {
      setReportError(error.message);
      setDailyReport(null);
    } finally {
      setReportLoading(false);
    }
  }

  useEffect(() => {
    loadDailyReport(reportDate);
  }, [reportDate]);

  async function sendReading(fridgeId, temperature, timestamp) {
    const response = await fetch(`${API_URL}/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        fridgeId,
        temperature,
        timestamp: timestamp || new Date().toISOString()
      })
    });

    if (!response.ok) throw new Error(`API error: ${response.status}`);

    const result = await response.json();
    await loadData();
    return result;
  }

  async function demo(type) {
    setLoading(true);
    setMessage("Sending reading to AWS...");

    try {
      let result;
      if (type === "normal" || type === "recovery") {
        result = await sendReading("FRIDGE-DASH-001", 5);
      } else if (type === "spike") {
        result = await sendReading("FRIDGE-DASH-001", 10);
      } else {
        // A single high reading only creates SPIKE_SUSPECT. For a classroom
        // demo, send a safe reset, then two out-of-range readings whose
        // timestamps are six minutes apart to exercise the 5-minute rule.
        const fridgeId = "FRIDGE-DEMO-001";
        const demoNow = Date.now();

        setMessage("Preparing demo fridge and simulating a sustained excursion...");
        await sendReading(
          fridgeId,
          5,
          new Date(demoNow - 7 * 60 * 1000).toISOString()
        );
        await sendReading(
          fridgeId,
          10,
          new Date(demoNow - 6 * 60 * 1000).toISOString()
        );
        result = await sendReading(
          fridgeId,
          10.5,
          new Date(demoNow).toISOString()
        );
      }

      if (type === "breach") {
        setMessage(
          `Sustained breach result: ${result.status}. Incident created: ${result.incidentCreated ? "YES" : "NO"}. Check Incident Management.`
        );
      } else {
        setMessage(`AWS processed reading: ${result.status}`);
      }
    } catch (error) {
      setMessage(`Request failed: ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function updateIncident(incidentId, action) {
    setLoading(true);
    setMessage(`Processing incident ${action}...`);

    try {
      const response = await fetch(
        `${API_URL}/incidents/${encodeURIComponent(incidentId)}/${action}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ actor: "ColdPulse Dashboard" })
        }
      );

      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error || `Request failed: ${response.status}`);
      }

      await loadData();
      setMessage(result.message || `Incident ${action} successful`);
    } catch (error) {
      setMessage(`Incident action failed: ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  const healthy = fridges.filter(f => f.status === "HEALTHY").length;
  const breach = fridges.filter(f => f.status === "BREACH").length;
  const stale = fridges.filter(f => f.status === "STALE").length;
  const suspected = fridges.filter(f => f.status === "SPIKE_SUSPECT").length;
  const openIncidents = incidents.filter(i => i.status !== "RESOLVED");
  const sortedLogs = useMemo(
    () => [...logs].sort((a, b) =>
      new Date(b.timestamp) - new Date(a.timestamp)
    ),
    [logs]
  );

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>❄ ColdPulse</h1>
          <p>Vaccine Cold-Chain Monitoring System</p>
        </div>
        <span className="live">● LIVE AWS MONITORING</span>
      </header>

      <section className="welcome">
        <div>
          <h2>Monitoring Dashboard</h2>
          <p>Live temperature monitoring, fridge health and incident tracking</p>
          <small className="last-updated">
            {lastUpdated ? `Last updated: ${lastUpdated.toLocaleTimeString()}` : message}
          </small>
        </div>
        <div className="safe-range">
          SAFE TEMPERATURE RANGE
          <strong>2°C – 8°C</strong>
        </div>
      </section>

      <section className="stats">
        <div className="stat"><span>Total Fridges</span><strong>{fridges.length}</strong></div>
        <div className="stat"><span>Healthy</span><strong className="green">{healthy}</strong></div>
        <div className="stat"><span>Breaches</span><strong className="red">{breach}</strong></div>
        <div className="stat"><span>Stale</span><strong className="orange">{stale}</strong></div>
        <div className="stat"><span>Spike Suspected</span><strong className="orange">{suspected}</strong></div>
        <div className="stat"><span>Open Incidents</span><strong className="red">{openIncidents.length}</strong></div>
      </section>


      <section className="section report-section">
        <div className="section-heading">
          <div>
            <h2>Daily Compliance Report</h2>
            <p>Temperature compliance calculated from readings stored in DynamoDB</p>
          </div>
          <div className="report-controls">
            <input
              type="date"
              value={reportDate}
              onChange={event => setReportDate(event.target.value)}
              aria-label="Report date"
            />
            <button
              className="refresh-button"
              disabled={reportLoading}
              onClick={() => loadDailyReport(reportDate)}
            >
              {reportLoading ? "Loading..." : "Refresh Report"}
            </button>
            <a
              className="csv-button"
              href={`${API_URL}/reports/daily.csv?date=${encodeURIComponent(reportDate)}`}
              target="_blank"
              rel="noreferrer"
            >
              Export CSV
            </a>
          </div>
        </div>

        {reportError && <p className="report-error">{reportError}</p>}
        {reportLoading && <p>Loading compliance report...</p>}

        {dailyReport && !reportLoading && (
          <>
            <div className="report-stats">
              <div className="report-stat">
                <span>Overall Compliance</span>
                <strong>{Number(dailyReport.overallCompliancePercentage || 0).toFixed(1)}%</strong>
              </div>
              <div className="report-stat">
                <span>Total Readings</span>
                <strong>{dailyReport.totalReadings || 0}</strong>
              </div>
              <div className="report-stat">
                <span>Safe Readings</span>
                <strong className="green">{dailyReport.safeReadings || 0}</strong>
              </div>
              <div className="report-stat">
                <span>Out-of-Range</span>
                <strong className="red">{dailyReport.outOfRangeReadings || 0}</strong>
              </div>
              <div className="report-stat">
                <span>Incidents</span>
                <strong>{dailyReport.incidentCount || 0}</strong>
              </div>
            </div>

            <h3>Fridge Compliance Breakdown</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Fridge</th>
                    <th>Readings</th>
                    <th>Safe</th>
                    <th>Out of Range</th>
                    <th>Minimum °C</th>
                    <th>Maximum °C</th>
                    <th>Compliance</th>
                  </tr>
                </thead>
                <tbody>
                  {(dailyReport.fridges || []).map(fridge => (
                    <tr key={fridge.fridgeId}>
                      <td>{fridge.fridgeId}</td>
                      <td>{fridge.totalReadings}</td>
                      <td>{fridge.safeReadings}</td>
                      <td>{fridge.outOfRangeReadings}</td>
                      <td>{fridge.minimumTemperature ?? "—"}</td>
                      <td>{fridge.maximumTemperature ?? "—"}</td>
                      <td>
                        <strong>
                          {Number(fridge.compliancePercentage || 0).toFixed(1)}%
                        </strong>
                      </td>
                    </tr>
                  ))}
                  {!(dailyReport.fridges || []).length && (
                    <tr>
                      <td colSpan="7">No readings recorded for this date.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <h3>Daily Incident Summary</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Incident ID</th>
                    <th>Fridge</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Resolved</th>
                  </tr>
                </thead>
                <tbody>
                  {(dailyReport.incidents || []).map(item => (
                    <tr key={item.incidentId}>
                      <td>{item.incidentId}</td>
                      <td>{item.fridgeId}</td>
                      <td>{item.severity || "—"}</td>
                      <td>{item.status || "—"}</td>
                      <td>{formatTime(item.createdAt || item.startedAt)}</td>
                      <td>{formatTime(item.resolvedAt)}</td>
                    </tr>
                  ))}
                  {!(dailyReport.incidents || []).length && (
                    <tr>
                      <td colSpan="6">No incidents recorded for this date.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <p className="report-note">{dailyReport.note}</p>
          </>
        )}
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <h2>Fridge Monitoring</h2>
            <p>Current state of registered vaccine refrigerators</p>
          </div>
          <button className="refresh-button" onClick={() =>
            loadData().catch(error => setMessage(error.message))
          }>↻ Refresh</button>
        </div>

        <div className="fridge-grid">
          {fridges.map(f => {
            const status = f.status || "UNKNOWN";
            const temperature = Number(f.temperature);
            return (
              <article className="fridge" key={f.fridgeId}>
                <div className="fridge-head">
                  <strong>▣ {f.fridgeId}</strong>
                  <span className={`status ${status.toLowerCase()}`}>
                    {STATUS_LABELS[status] || status}
                  </span>
                </div>
                <div className="temperature">
                  {Number.isFinite(temperature) ? temperature.toFixed(1) : "—"}°C
                </div>
                <div className="meter">
                  <span className={status.toLowerCase()}
                    style={{ width: `${Math.min(100, Math.max(0, temperature / 14 * 100))}%` }} />
                </div>
                <div className="fridge-details">
                  <span>Safe range: 2°C – 8°C</span>
                  <span>Last reading: {formatTime(f.lastReadingTime)}</span>
                </div>
              </article>
            );
          })}
          {!fridges.length && <div className="empty-state">No fridge records returned by AWS yet.</div>}
        </div>
      </section>

      <section className="section">
        <h2>Historical Temperature</h2>
        <p className="section-description">Latest 24 available readings from DynamoDB</p>
        <TemperatureChart readings={logs} />
      </section>

      <section className="section demo">
        <h2>Live Demonstration Controls</h2>
        <p>Send test temperature readings to your AWS Lambda backend.</p>
        <div className="buttons">
          <button disabled={loading} onClick={() => demo("normal")}>Normal · 5°C</button>
          <button disabled={loading} onClick={() => demo("spike")}>Temperature Spike · 10°C</button>
          <button className="danger" disabled={loading} onClick={() => demo("breach")}>Breach Test · 10.5°C</button>
          <button className="recovery" disabled={loading} onClick={() => demo("recovery")}>Recovery · 5°C</button>
        </div>
        <div className="message">{loading ? "Processing..." : message}</div>
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <h2>Incident Management</h2>
            <p>Manage active incidents and preserve resolved history in DynamoDB</p>
          </div>
          <span className="record-count">{incidents.length} total incidents</span>
        </div>

        <h3>Open and Acknowledged Incidents ({openIncidents.length})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Incident ID</th><th>Fridge</th><th>Severity</th>
                <th>Temperature</th><th>Status</th><th>Created</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {openIncidents.map(item => (
                <tr key={item.incidentId}>
                  <td className="mono">{item.incidentId}</td>
                  <td>{item.fridgeId}</td>
                  <td>{item.severity || "—"}</td>
                  <td>{item.temperature != null ? `${item.temperature}°C` : "—"}</td>
                  <td>
                    <span className={`status ${(item.status || "").toLowerCase()}`}>
                      {item.status || "—"}
                    </span>
                  </td>
                  <td>{formatTime(item.createdAt || item.startedAt)}</td>
                  <td>
                    <div className="incident-actions">
                      {item.status === "OPEN" && (
                        <button disabled={loading}
                          onClick={() => updateIncident(item.incidentId, "acknowledge")}>
                          Acknowledge
                        </button>
                      )}
                      <button className="danger" disabled={loading}
                        onClick={() => updateIncident(item.incidentId, "resolve")}>
                        Resolve
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!openIncidents.length && (
                <tr><td colSpan="7">No open incidents. All clear.</td></tr>
              )}
            </tbody>
          </table>
        </div>

        <h3 className="resolved-heading">Resolved Incident History</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Incident ID</th><th>Fridge</th><th>Severity</th>
                <th>Temperature</th><th>Created</th><th>Resolved</th><th>Resolved By</th>
              </tr>
            </thead>
            <tbody>
              {incidents.filter(item => item.status === "RESOLVED").map(item => (
                <tr key={item.incidentId}>
                  <td className="mono">{item.incidentId}</td>
                  <td>{item.fridgeId}</td>
                  <td>{item.severity || "—"}</td>
                  <td>{item.temperature != null ? `${item.temperature}°C` : "—"}</td>
                  <td>{formatTime(item.createdAt || item.startedAt)}</td>
                  <td>{formatTime(item.resolvedAt)}</td>
                  <td>{item.resolvedBy || "Automatic recovery"}</td>
                </tr>
              ))}
              {!incidents.some(item => item.status === "RESOLVED") && (
                <tr><td colSpan="7">No resolved incidents recorded yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <h2>Recent Readings</h2>
            <p>Latest temperature records stored in DynamoDB</p>
          </div>
          <span className="record-count">{sortedLogs.length} records loaded</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Timestamp</th><th>Fridge</th><th>Temperature</th><th>Classification</th></tr>
            </thead>
            <tbody>
              {sortedLogs.slice(0, 100).map((item, index) => {
                const status = getReadingStatus(item.temperature);
                return (
                  <tr key={`${item.fridgeId}-${item.timestamp}-${index}`}>
                    <td>{formatTime(item.timestamp)}</td>
                    <td>{item.fridgeId}</td>
                    <td><strong>{Number(item.temperature).toFixed(1)}°C</strong></td>
                    <td><span className={`status ${status === "HEALTHY" ? "healthy" : "breach"}`}>
                      {status}
                    </span></td>
                  </tr>
                );
              })}
              {!sortedLogs.length && (
                <tr><td colSpan="4">No readings have been recorded yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <footer>ColdPulse · AWS Serverless Project · Vaccine Cold-Chain Monitoring</footer>
    </div>
  );
}

export default App;
