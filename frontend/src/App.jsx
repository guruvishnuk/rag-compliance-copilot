import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  FileText,
  MessageSquare,
  History,
  Upload,
  Trash2,
  RefreshCw,
  Eye,
  Send,
  ShieldCheck,
  CheckCircle2,
} from "lucide-react";
import {
  getDocumentStats,
  listDocuments,
  uploadDocument,
  getDocumentChunks,
  reprocessDocument,
  deleteDocument,
  askDocuments,
  listConversations,
  getConversation,
  deleteConversation,
} from "./api/client";

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [toast, setToast] = useState(null);

  // Dashboard & Documents
  const [stats, setStats] = useState(null);
  const [docs, setDocs] = useState([]);
  const [filterType, setFilterType] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [uploading, setUploading] = useState(false);
  const [previewDoc, setPreviewDoc] = useState(null);

  // Chat
  const [selectedDocId, setSelectedDocId] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [sources, setSources] = useState([]);
  const [citations, setCitations] = useState([]);
  const [verifications, setVerifications] = useState([]);
  const [query, setQuery] = useState("");
  const [asking, setAsking] = useState(false);

  // Conversations
  const [conversations, setConversations] = useState([]);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const refreshDashboard = async () => {
    try {
      const [s, d] = await Promise.all([
        getDocumentStats(),
        listDocuments({
          ...(filterType ? { file_type: filterType } : {}),
          ...(filterStatus ? { status: filterStatus } : {}),
        }),
      ]);
      setStats(s);
      setDocs(d.documents || []);
    } catch (err) {
      showToast("Failed to load backend data. Is FastAPI running on :8001?");
    }
  };

  const refreshConversations = async () => {
    try {
      const data = await listConversations();
      setConversations(data.conversations || []);
    } catch {
      showToast("Failed to load conversations");
    }
  };

  useEffect(() => {
    refreshDashboard();
  }, [filterType, filterStatus]);

  useEffect(() => {
    if (tab === "conversations") {
      refreshConversations();
    }
  }, [tab]);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadDocument(file);
      showToast(`Uploaded ${res.filename} (${res.total_chunks} chunks)`);
      await refreshDashboard();
    } catch (err) {
      showToast(err.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handlePreview = async (docId) => {
    try {
      const data = await getDocumentChunks(docId);
      setPreviewDoc(data);
    } catch {
      showToast("Failed to load document chunks");
    }
  };

  const handleReprocess = async (docId) => {
    try {
      await reprocessDocument(docId);
      showToast(`Reprocessed document #${docId}`);
      await refreshDashboard();
    } catch {
      showToast("Reprocess failed");
    }
  };

  const handleDeleteDoc = async (docId) => {
    try {
      await deleteDocument(docId);
      showToast(`Deleted document #${docId}`);
      if (previewDoc?.document_id === docId) setPreviewDoc(null);
      await refreshDashboard();
    } catch {
      showToast("Delete failed");
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!query.trim() || asking) return;
    const userText = query.trim();
    setQuery("");
    setMessages((prev) => [...prev, { role: "user", content: userText }]);
    setAsking(true);

    try {
      const res = await askDocuments({
        query: userText,
        top_k: 5,
        document_id: selectedDocId ? Number(selectedDocId) : null,
        session_id: sessionId,
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          citation_verification_status: res.citation_verification_status,
          citation_verifications: res.citation_verifications || [],
        },
      ]);
      setSources(res.sources || []);
      setCitations(res.citations || []);
      setVerifications(res.citation_verifications || []);
    } catch (err) {
      showToast(err.response?.data?.detail || "Failed to get answer");
    } finally {
      setAsking(false);
    }
  };

  const handleLoadSession = async (sid) => {
    try {
      const data = await getConversation(sid);
      setSessionId(data.session_id);
      setMessages(
        (data.messages || []).map((m) => ({ role: m.role, content: m.content }))
      );
      setSources([]);
      setCitations([]);
      setVerifications([]);
      setTab("chat");
    } catch {
      showToast("Failed to load conversation");
    }
  };

  const handleDeleteSession = async (sid) => {
    try {
      await deleteConversation(sid);
      showToast("Conversation deleted");
      if (sessionId === sid) {
        setSessionId(null);
        setMessages([]);
      }
      await refreshConversations();
    } catch {
      showToast("Failed to delete conversation");
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={18} />
          </div>
          <span>Compliance Copilot</span>
        </div>

        <nav className="nav">
          <button
            className={`nav-btn ${tab === "dashboard" ? "active" : ""}`}
            onClick={() => setTab("dashboard")}
          >
            <LayoutDashboard size={16} /> Dashboard
          </button>
          <button
            className={`nav-btn ${tab === "documents" ? "active" : ""}`}
            onClick={() => setTab("documents")}
          >
            <FileText size={16} /> Documents
          </button>
          <button
            className={`nav-btn ${tab === "chat" ? "active" : ""}`}
            onClick={() => setTab("chat")}
          >
            <MessageSquare size={16} /> AI Chat
          </button>
          <button
            className={`nav-btn ${tab === "conversations" ? "active" : ""}`}
            onClick={() => setTab("conversations")}
          >
            <History size={16} /> Conversations
          </button>
        </nav>

        <div className="sidebar-footer">
          <span className="live-dot" />
          <span>Backend connected</span>
        </div>
      </aside>

      <main className="main">
        {tab === "dashboard" && (
          <div className="panel-animate">
            <h1 className="page-title">Dashboard</h1>
            <p className="page-sub">Live overview from PostgreSQL + pgvector</p>

            <div className="grid-4">
              <div className="card stat-card">
                <div className="stat-label">Total Documents</div>
                <div className="stat-val">{stats?.total_documents ?? "—"}</div>
              </div>
              <div className="card stat-card">
                <div className="stat-label">Ready</div>
                <div className="stat-val" style={{ color: "var(--mint)" }}>
                  {stats?.document_status?.ready ?? "—"}
                </div>
              </div>
              <div className="card stat-card">
                <div className="stat-label">Total Chunks</div>
                <div className="stat-val" style={{ color: "var(--gold)" }}>
                  {stats?.total_chunks ?? "—"}
                </div>
              </div>
              <div className="card stat-card">
                <div className="stat-label">Failed</div>
                <div className="stat-val" style={{ color: "var(--coral)" }}>
                  {stats?.document_status?.failed ?? "—"}
                </div>
              </div>
            </div>

            <div className="card">
              <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
                <strong>Recent Documents</strong>
                <button className="btn" onClick={() => setTab("documents")}>
                  Manage Documents
                </button>
              </div>
              {docs.length === 0 ? (
                <p style={{ color: "var(--muted)", fontSize: 14 }}>No documents uploaded yet.</p>
              ) : (
                docs.slice(0, 5).map((d) => (
                  <div
                    key={d.document_id}
                    className="row"
                    style={{
                      justifyContent: "space-between",
                      padding: "10px 0",
                      borderTop: "1px solid var(--border)",
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 500 }}>{d.filename}</div>
                      <div className="mono" style={{ color: "var(--muted)" }}>
                        ID #{d.document_id} • {d.file_type.toUpperCase()} • {d.total_chunks} chunks
                      </div>
                    </div>
                    <span
                      className={`badge ${
                        d.status === "ready"
                          ? "badge-ready"
                          : d.status === "failed"
                          ? "badge-failed"
                          : "badge-other"
                      }`}
                    >
                      {d.status}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {tab === "documents" && (
          <div className="panel-animate">
            <h1 className="page-title">Documents</h1>
            <p className="page-sub">Upload PDF/DOCX, filter, preview chunks, reprocess, or delete</p>

            <div className="card" style={{ marginBottom: 16 }}>
              <div className="row" style={{ justifyContent: "space-between" }}>
                <div className="row">
                  <select
                    className="select"
                    value={filterType}
                    onChange={(e) => setFilterType(e.target.value)}
                  >
                    <option value="">All Types</option>
                    <option value="pdf">PDF</option>
                    <option value="docx">DOCX</option>
                  </select>
                  <select
                    className="select"
                    value={filterStatus}
                    onChange={(e) => setFilterStatus(e.target.value)}
                  >
                    <option value="">All Statuses</option>
                    <option value="ready">Ready</option>
                    <option value="failed">Failed</option>
                    <option value="processing">Processing</option>
                    <option value="uploaded">Uploaded</option>
                  </select>
                </div>

                <label className="btn btn-primary">
                  <Upload size={15} />
                  {uploading ? "Uploading..." : "Upload PDF / DOCX"}
                  <input
                    type="file"
                    accept=".pdf,.docx"
                    onChange={handleUpload}
                    style={{ display: "none" }}
                    disabled={uploading}
                  />
                </label>
              </div>
            </div>

            <div className="card" style={{ marginBottom: 16 }}>
              {docs.map((d) => (
                <div
                  key={d.document_id}
                  className="row"
                  style={{
                    justifyContent: "space-between",
                    padding: "12px 0",
                    borderBottom: "1px solid var(--border)",
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600 }}>{d.filename}</div>
                    <div className="mono" style={{ color: "var(--muted)" }}>
                      ID #{d.document_id} • {d.file_type.toUpperCase()} • {d.total_chunks} chunks
                    </div>
                  </div>
                  <div className="row">
                    <span
                      className={`badge ${
                        d.status === "ready" ? "badge-ready" : "badge-other"
                      }`}
                    >
                      {d.status}
                    </span>
                    <button className="btn" onClick={() => handlePreview(d.document_id)}>
                      <Eye size={14} /> Chunks
                    </button>
                    <button className="btn" onClick={() => handleReprocess(d.document_id)}>
                      <RefreshCw size={14} /> Reprocess
                    </button>
                    <button
                      className="btn btn-danger"
                      onClick={() => handleDeleteDoc(d.document_id)}
                    >
                      <Trash2 size={14} /> Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {previewDoc && (
              <div className="card">
                <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
                  <strong>
                    Chunks Preview — {previewDoc.filename} ({previewDoc.total_chunks})
                  </strong>
                  <button className="btn" onClick={() => setPreviewDoc(null)}>
                    Close
                  </button>
                </div>
                {previewDoc.chunks.map((c) => (
                  <div
                    key={c.chunk_id}
                    style={{
                      padding: "10px 12px",
                      borderRadius: 10,
                      border: "1px solid var(--border)",
                      marginBottom: 8,
                    }}
                  >
                    <div className="mono" style={{ color: "var(--cyan)", marginBottom: 4 }}>
                      Chunk #{c.chunk_index} • Page {c.page_number ?? "N/A"}
                    </div>
                    <div style={{ fontSize: 13, color: "var(--muted)" }}>{c.content}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {tab === "chat" && (
          <div className="panel-animate">
            <div className="row" style={{ justifyContent: "space-between", marginBottom: 14 }}>
              <div>
                <h1 className="page-title">AI Chat</h1>
                <p className="page-sub" style={{ marginBottom: 0 }}>
                  Hybrid search + BGE reranker + Groq RAG with page-level citations
                </p>
              </div>
              <div className="row">
                <select
                  className="select"
                  value={selectedDocId}
                  onChange={(e) => setSelectedDocId(e.target.value)}
                >
                  <option value="">All Documents</option>
                  {docs.map((d) => (
                    <option key={d.document_id} value={d.document_id}>
                      #{d.document_id} — {d.filename}
                    </option>
                  ))}
                </select>
                <button
                  className="btn"
                  onClick={() => {
                    setSessionId(null);
                    setMessages([]);
                    setSources([]);
                    setCitations([]);
                    setVerifications([]);
                  }}
                >
                  New Chat
                </button>
              </div>
            </div>

            <div className="chat-layout">
              <div className="card chat-box">
                <div className="messages">
                  {messages.length === 0 && (
                    <div style={{ color: "var(--muted)", fontSize: 14, padding: 12 }}>
                      Ask a question about your uploaded documents. Follow-up questions
                      automatically use conversation history.
                    </div>
                  )}
                  {messages.map((m, idx) => (
                    <div
                      key={idx}
                      className={`msg ${m.role === "user" ? "msg-user" : "msg-assistant"}`}
                    >
                      <div>{m.content}</div>
                      {m.role === "assistant" &&
                        m.citation_verification_status &&
                        m.citation_verification_status !== "none" && (
                          <div style={{ marginTop: 8 }}>
                            <span
                              className={`badge ${
                                m.citation_verification_status === "verified"
                                  ? "badge-ready"
                                  : m.citation_verification_status === "partially_verified"
                                  ? "badge-other"
                                  : "badge-failed"
                              }`}
                            >
                              {m.citation_verification_status === "verified"
                                ? "Quote Verified"
                                : m.citation_verification_status === "partially_verified"
                                ? "Partially Verified"
                                : "Unverified Sources"}
                            </span>
                          </div>
                        )}
                    </div>
                  ))}
                  {asking && (
                    <div className="msg msg-assistant" style={{ color: "var(--muted)" }}>
                      Searching documents and generating grounded answer...
                    </div>
                  )}
                </div>

                <form onSubmit={handleAsk} className="row" style={{ marginTop: 12 }}>
                  <input
                    className="input"
                    style={{ flex: 1 }}
                    placeholder="Ask a compliance or document question..."
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                  />
                  <button className="btn btn-primary" type="submit" disabled={asking}>
                    <Send size={14} /> Ask
                  </button>
                </form>
              </div>

              <div className="card">
                <div className="row" style={{ justifyContent: "space-between", marginBottom: 10 }}>
                  <strong>Evidence & Citations</strong>
                  {citations.length > 0 && (
                    <span className="badge badge-ready">
                      <CheckCircle2 size={11} style={{ marginRight: 4 }} />
                      {citations.length} cited
                    </span>
                  )}
                </div>

                <div className="evidence-list">
                  {sources.length === 0 ? (
                    <p style={{ color: "var(--muted)", fontSize: 13 }}>
                      Sources and citations for the latest answer will appear here.
                    </p>
                  ) : (
                    sources.map((s) => {
                      const isCited = citations.some(
                        (c) => c.source_number === s.source_number
                      );
                      const verif = verifications.find(
                        (v) => v.source_number === s.source_number
                      );
                      return (
                        <div
                          key={s.chunk_id}
                          style={{
                            padding: 10,
                            borderRadius: 10,
                            border: `1px solid ${
                              verif?.verification_status === "verified"
                                ? "rgba(0, 229, 163, 0.45)"
                                : verif?.verification_status === "unverified"
                                ? "rgba(255, 92, 119, 0.45)"
                                : isCited
                                ? "rgba(0, 229, 163, 0.3)"
                                : "var(--border)"
                            }`,
                            background: isCited
                              ? "rgba(0, 229, 163, 0.06)"
                              : "transparent",
                          }}
                        >
                          <div className="row" style={{ justifyContent: "space-between" }}>
                            <span className="mono" style={{ color: "var(--mint)" }}>
                              [SOURCE {s.source_number}] p.{s.page_number ?? "?"}
                            </span>
                            <div className="row" style={{ gap: 6 }}>
                              {isCited && <span className="badge badge-ready">Cited</span>}
                              {verif?.verification_status === "verified" && (
                                <span className="badge badge-ready">Verified</span>
                              )}
                              {verif?.verification_status === "partially_verified" && (
                                <span className="badge badge-other">Partially Verified</span>
                              )}
                              {verif?.verification_status === "unverified" && (
                                <span className="badge badge-failed">Unverified</span>
                              )}
                            </div>
                          </div>
                          <div style={{ fontSize: 13, fontWeight: 500, marginTop: 4 }}>
                            {s.document}
                          </div>
                          <div className="mono" style={{ color: "var(--muted)", marginTop: 2 }}>
                            Chunk #{s.chunk_index} • Score {s.reranker_score}
                          </div>
                          {verif?.matched_quote && (
                            <blockquote
                              style={{
                                marginTop: 6,
                                paddingLeft: 8,
                                borderLeft: "2px solid var(--mint)",
                                fontSize: 12,
                                color: "var(--text)",
                                whiteSpace: "pre-wrap",
                              }}
                            >
                              {verif.matched_quote}
                            </blockquote>
                          )}
                          {verif?.reason && (
                            <div style={{ marginTop: 4, fontSize: 11, color: "var(--red)" }}>
                              {verif.reason}
                            </div>
                          )}
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {tab === "conversations" && (
          <div className="panel-animate">
            <h1 className="page-title">Conversation History</h1>
            <p className="page-sub">Resume or delete saved multi-turn sessions</p>

            <div className="card">
              {conversations.length === 0 ? (
                <p style={{ color: "var(--muted)", fontSize: 14 }}>
                  No saved conversations yet.
                </p>
              ) : (
                conversations.map((c) => (
                  <div
                    key={c.session_id}
                    className="row"
                    style={{
                      justifyContent: "space-between",
                      padding: "12px 0",
                      borderBottom: "1px solid var(--border)",
                    }}
                  >
                    <div>
                      <div className="mono">{c.session_id}</div>
                      <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 2 }}>
                        {c.total_messages} messages •{" "}
                        {new Date(c.created_at).toLocaleString()}
                      </div>
                    </div>
                    <div className="row">
                      <button
                        className="btn"
                        onClick={() => handleLoadSession(c.session_id)}
                      >
                        Open in Chat
                      </button>
                      <button
                        className="btn btn-danger"
                        onClick={() => handleDeleteSession(c.session_id)}
                      >
                        <Trash2 size={14} /> Delete
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </main>

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
