import { useState, useEffect } from "react";
import ImageUpload from "./components/ImageUpload";
import ResultDisplay from "./components/ResultDisplay";
import ScanLogs from "./components/ScanLogs";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function App() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [preview, setPreview] = useState(null);
  const [logs, setLogs] = useState([]);
  const [activeTab, setActiveTab] = useState("scan");

  const fetchLogs = async () => {
    try {
      const res = await fetch(`${API_URL}/api/logs`);
      if (res.ok) {
        const data = await res.json();
        setLogs(data.logs || []);
      }
    } catch {
      // Silently fail for logs
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  const handleUpload = async (file) => {
    setLoading(true);
    setError(null);
    setResult(null);

    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target.result);
    reader.readAsDataURL(file);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_URL}/api/detect`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Detection failed");
      }

      setResult(data);
      fetchLogs(); // Refresh logs after successful scan
    } catch (err) {
      setError(err.message || "Failed to connect to server");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResult(null);
    setError(null);
    setPreview(null);
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <div className="logo-icon">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <rect x="2" y="6" width="20" height="12" rx="2" />
                <path d="M6 12h2M10 12h4M16 12h2" />
              </svg>
            </div>
            <div>
              <h1>ANPR System</h1>
              <span className="version">v1.0 MVP — YOLO + PaddleOCR</span>
            </div>
          </div>
          <nav className="nav">
            <button
              className={`nav-btn ${activeTab === "scan" ? "active" : ""}`}
              onClick={() => setActiveTab("scan")}
            >
              Scan
            </button>
            <button
              className={`nav-btn ${activeTab === "logs" ? "active" : ""}`}
              onClick={() => {
                setActiveTab("logs");
                fetchLogs();
              }}
            >
              Logs
            </button>
          </nav>
        </div>
      </header>

      <main className="main">
        {activeTab === "scan" ? (
          <div className="scan-layout">
            <div className="upload-section">
              <ImageUpload
                onUpload={handleUpload}
                loading={loading}
                onReset={handleReset}
                hasResult={!!result}
              />
              {preview && (
                <div className="preview-card">
                  <h3>Uploaded Image</h3>
                  <img src={preview} alt="Uploaded" className="preview-img" />
                </div>
              )}
            </div>
            <div className="result-section">
              {loading && (
                <div className="loading-card">
                  <div className="spinner" />
                  <p>Processing image...</p>
                  <span>Running YOLO detection + PaddleOCR</span>
                </div>
              )}
              {error && (
                <div className="error-card">
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <circle cx="12" cy="12" r="10" />
                    <path d="M15 9l-6 6M9 9l6 6" />
                  </svg>
                  <p>{error}</p>
                </div>
              )}
              {result && <ResultDisplay result={result} />}
            </div>
          </div>
        ) : (
          <ScanLogs logs={logs} onRefresh={fetchLogs} />
        )}
      </main>

      <footer className="footer">
        <p>
          100% Free & Open Source — YOLOv8 + PaddleOCR — Works Globally
        </p>
      </footer>
    </div>
  );
}

export default App;
