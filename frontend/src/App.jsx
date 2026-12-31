import { useState, useEffect } from "react";
import {
  Ticket,
  ShieldAlert,
  BarChart3,
  CheckCircle2,
  XCircle,
  Loader2,
  Clock,
  FileText,
  Layers,
} from "lucide-react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [activeTab, setActiveTab] = useState("triage");

  // --- Tab 1: Ticket Triage State ---
  const [ticketText, setTicketText] = useState(
    "I need Read/Write access to \\\\fileserver\\finance-reports for the Q4 audit."
  );
  const [triageResult, setTriageResult] = useState(null);
  const [triageLoading, setTriageLoading] = useState(false);
  const [triageError, setTriageError] = useState("");

  // --- Tab 2: Change Management (HITL) State ---
  const [scenarioId, setScenarioId] = useState("db-migration");
  const [changeState, setChangeState] = useState(null);
  const [changeLoading, setChangeLoading] = useState(false);
  const [changeError, setChangeError] = useState("");
  const [finalDecision, setFinalDecision] = useState(null);

  // --- Tab 3: Incident Analytics State ---
  const [kpis, setKpis] = useState(null);
  const [bottlenecks, setBottlenecks] = useState([]);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState("");

  useEffect(() => {
    if (activeTab === "analytics" && !kpis) {
      fetchAnalytics();
    }
  }, [activeTab]);

  const handleTriage = async (e) => {
    e.preventDefault();
    setTriageLoading(true);
    setTriageError("");
    setTriageResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/triage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticket_text: ticketText }),
      });
      if (!res.ok) throw new Error(await res.text());
      setTriageResult(await res.json());
    } catch (err) {
      setTriageError(err.message || "Failed to run ticket triage.");
    } finally {
      setTriageLoading(false);
    }
  };

  const handleStartChange = async () => {
    setChangeLoading(true);
    setChangeError("");
    setChangeState(null);
    setFinalDecision(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/change/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario_id: scenarioId }),
      });
      if (!res.ok) throw new Error(await res.text());
      setChangeState(await res.json());
    } catch (err) {
      setChangeError(err.message || "Failed to start RFC workflow.");
    } finally {
      setChangeLoading(false);
    }
  };

  const handleDecision = async (decision) => {
    if (!changeState?.thread_id) return;
    setChangeLoading(true);
    setChangeError("");
    try {
      const res = await fetch(`${API_BASE}/api/v1/change/decide`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: changeState.thread_id,
          decision,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setFinalDecision(data);
    } catch (err) {
      setChangeError(err.message || "Failed to submit decision.");
    } finally {
      setChangeLoading(false);
    }
  };

  const fetchAnalytics = async () => {
    setAnalyticsLoading(true);
    setAnalyticsError("");
    try {
      const [kpiRes, botRes] = await Promise.all([
        fetch(`${API_BASE}/api/v1/analytics/kpis`),
        fetch(`${API_BASE}/api/v1/analytics/bottlenecks?top_n=5`),
      ]);
      if (!kpiRes.ok || !botRes.ok) throw new Error("Failed to fetch analytics.");
      setKpis(await kpiRes.json());
      const botData = await botRes.json();
      setBottlenecks(botData.bottlenecks || []);
    } catch (err) {
      setAnalyticsError(err.message || "Backend unavailable.");
    } finally {
      setAnalyticsLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="brand">
          <Layers size={24} />
          <div>
            <h1>OpsPilot AI</h1>
            <p>Multi-Agent ITSM Operations Platform</p>
          </div>
        </div>
        <nav className="tabs">
          <button
            className={activeTab === "triage" ? "tab active" : "tab"}
            onClick={() => setActiveTab("triage")}
          >
            <Ticket size={16} /> Ticket Triage
          </button>
          <button
            className={activeTab === "change" ? "tab active" : "tab"}
            onClick={() => setActiveTab("change")}
          >
            <ShieldAlert size={16} /> Change RFC (HITL)
          </button>
          <button
            className={activeTab === "analytics" ? "tab active" : "tab"}
            onClick={() => setActiveTab("analytics")}
          >
            <BarChart3 size={16} /> Incident Analytics
          </button>
        </nav>
      </header>

      <main className="main-content">
        {/* TAB 1: TICKET TRIAGE */}
        {activeTab === "triage" && (
          <section className="card">
            <h2>Intelligent Ticket Triage</h2>
            <p className="subtitle">
              LangGraph pipeline: <strong>Classifier</strong> →{" "}
              <strong>Knowledge RAG</strong> → <strong>Synthesizer</strong>
            </p>
            <form onSubmit={handleTriage} className="form-stack">
              <textarea
                rows={4}
                value={ticketText}
                onChange={(e) => setTicketText(e.target.value)}
                placeholder="Paste an IT support ticket..."
              />
              <button type="submit" className="btn-primary" disabled={triageLoading}>
                {triageLoading ? (
                  <>
                    <Loader2 size={16} className="spin" /> Running Agents (~30-50s on CPU)...
                  </>
                ) : (
                  "Run Ticket Triage"
                )}
              </button>
            </form>

            {triageError && <div className="alert error">{triageError}</div>}

            {triageResult && (
              <div className="result-grid">
                <div className="panel">
                  <h3>Classification</h3>
                  <div className="badges">
                    <span className="badge blue">{triageResult.category}</span>
                    <span className="badge amber">{triageResult.priority}</span>
                  </div>
                  <p>{triageResult.classification_reasoning}</p>
                  <h4>
                    <FileText size={14} /> RAG Sources
                  </h4>
                  <ul className="source-list">
                    {triageResult.sources.map((s, i) => (
                      <li key={i}>{s.split("\\").pop().split("/").pop()}</li>
                    ))}
                  </ul>
                </div>

                <div className="panel">
                  <h3>Recommendation</h3>
                  <p>
                    <strong>Team:</strong> {triageResult.recommendation?.assigned_team}
                  </p>
                  <p>
                    <Clock size={14} /> <strong>SLA Target:</strong>{" "}
                    {triageResult.recommendation?.sla_target}
                  </p>
                  <p>{triageResult.recommendation?.summary}</p>
                  <h4>Action Steps</h4>
                  <ol>
                    {(triageResult.recommendation?.action_steps || []).map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                </div>
              </div>
            )}
          </section>
        )}

        {/* TAB 2: CHANGE MANAGEMENT RFC */}
        {activeTab === "change" && (
          <section className="card">
            <h2>Change Management & RFC Approval</h2>
            <p className="subtitle">
              Evaluates CMDB dependencies, drafts an RFC with rollback steps, and pauses at a LangGraph checkpoint for CAB approval.
            </p>
            <div className="inline-controls">
              <select
                value={scenarioId}
                onChange={(e) => setScenarioId(e.target.value)}
              >
                <option value="db-migration">db-migration (PostgreSQL 14 → 16)</option>
                <option value="security-patch">security-patch</option>
                <option value="cost-optimization">cost-optimization</option>
              </select>
              <button
                className="btn-primary"
                onClick={handleStartChange}
                disabled={changeLoading}
              >
                {changeLoading ? (
                  <>
                    <Loader2 size={16} className="spin" /> Working...
                  </>
                ) : (
                  "Generate Draft RFC"
                )}
              </button>
            </div>

            {changeError && <div className="alert error">{changeError}</div>}

            {changeState && (
              <div className="result-stack">
                <div className="approval-bar">
                  <div>
                    <span className="badge amber">
                      {finalDecision ? "COMPLETED" : changeState.status}
                    </span>{" "}
                    <small>Thread ID: {changeState.thread_id}</small>
                  </div>
                  {!finalDecision && (
                    <div className="btn-group">
                      <button
                        className="btn-approve"
                        onClick={() => handleDecision("approved")}
                        disabled={changeLoading}
                      >
                        <CheckCircle2 size={16} /> Approve RFC
                      </button>
                      <button
                        className="btn-reject"
                        onClick={() => handleDecision("rejected")}
                        disabled={changeLoading}
                      >
                        <XCircle size={16} /> Reject RFC
                      </button>
                    </div>
                  )}
                </div>

                {finalDecision && (
                  <div
                    className={
                      finalDecision.decision === "approved"
                        ? "alert success"
                        : "alert error"
                    }
                  >
                    <strong>Final Status:</strong> {finalDecision.final_status}
                  </div>
                )}

                <div className="result-grid">
                  <div className="panel">
                    <h3>Risk Assessment</h3>
                    <div className="badges">
                      <span className="badge blue">
                        {changeState.risk_assessment?.change_type}
                      </span>
                      <span className="badge red">
                        Risk: {changeState.risk_assessment?.risk_level}
                      </span>
                    </div>
                    <h4>Impacted Services</h4>
                    <p>
                      {(changeState.risk_assessment?.impacted_services || []).join(", ")}
                    </p>
                    <h4>Key Risks</h4>
                    <ul>
                      {(changeState.risk_assessment?.key_risks || []).map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="panel">
                    <h3>{changeState.rfc_draft?.title}</h3>
                    <p>{changeState.rfc_draft?.business_justification}</p>
                    <h4>Rollback Plan (RTO: {changeState.rfc_draft?.estimated_rto})</h4>
                    <ul>
                      {(changeState.rfc_draft?.rollback_plan || []).map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                    <h4>Testing Plan</h4>
                    <ul>
                      {(changeState.rfc_draft?.testing_plan || []).map((t, i) => (
                        <li key={i}>{t}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </section>
        )}

        {/* TAB 3: INCIDENT ANALYTICS */}
        {activeTab === "analytics" && (
          <section className="card">
            <h2>Incident Analytics</h2>
            <p className="subtitle">
              Computed directly via Pandas (no LLM guessing) and exposed over MCP Server.
            </p>
            {analyticsLoading && (
              <p>
                <Loader2 size={16} className="spin" /> Loading KPIs...
              </p>
            )}
            {analyticsError && <div className="alert error">{analyticsError}</div>}

            {kpis && (
              <>
                <div className="kpi-grid">
                  <div className="kpi-card">
                    <span>Unique Incidents</span>
                    <strong>{kpis.total_unique_incidents.toLocaleString()}</strong>
                  </div>
                  <div className="kpi-card">
                    <span>SLA Met %</span>
                    <strong>{kpis.sla_met_percent}%</strong>
                  </div>
                  <div className="kpi-card">
                    <span>Avg Resolution</span>
                    <strong>{kpis.avg_resolution_hours}h</strong>
                  </div>
                  <div className="kpi-card">
                    <span>Median Resolution</span>
                    <strong>{kpis.median_resolution_hours}h</strong>
                  </div>
                  <div className="kpi-card">
                    <span>Reassigned &gt; 3x</span>
                    <strong>{kpis.incidents_reassigned_gt_3.toLocaleString()}</strong>
                  </div>
                </div>

                <h3>Top 5 Bottleneck Assignment Groups</h3>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Assignment Group</th>
                        <th>Incidents</th>
                        <th>Avg Resolution (h)</th>
                        <th>SLA Violation %</th>
                        <th>Avg Reassignments</th>
                      </tr>
                    </thead>
                    <tbody>
                      {bottlenecks.map((row) => (
                        <tr key={row.assignment_group}>
                          <td><strong>{row.assignment_group}</strong></td>
                          <td>{row.incidents}</td>
                          <td>{row.avg_resolution_hours}h</td>
                          <td className="text-red">{row.sla_violation_percent}%</td>
                          <td>{row.avg_reassignments}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </section>
        )}
      </main>
    </div>
  );
}