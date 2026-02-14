import "./ScanLogs.css";

function ScanLogs({ logs, onRefresh }) {
  return (
    <div className="logs-container">
      <div className="logs-header">
        <div>
          <h2>Scan Logs</h2>
          <p className="logs-subtitle">{logs.length} records</p>
        </div>
        <button className="refresh-btn" onClick={onRefresh}>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="1 4 1 10 7 10" />
            <path d="M3.51 15a9 9 0 102.13-9.36L1 10" />
          </svg>
          Refresh
        </button>
      </div>

      {logs.length === 0 ? (
        <div className="logs-empty">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
            <polyline points="14 2 14 8 20 8" />
          </svg>
          <p>No scans yet</p>
          <span>Upload an image to get started</span>
        </div>
      ) : (
        <div className="logs-table-wrap">
          <table className="logs-table">
            <thead>
              <tr>
                <th>Plate</th>
                <th>Confidence</th>
                <th>Time</th>
                <th>Image</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log, i) => (
                <tr key={i}>
                  <td>
                    <span className="log-plate">{log.plate}</span>
                  </td>
                  <td>
                    <span className={`log-confidence ${getConfClass(log.confidence)}`}>
                      {(log.confidence * 100).toFixed(1)}%
                    </span>
                  </td>
                  <td className="log-time">{formatTime(log.timestamp)}</td>
                  <td className="log-image">{log.image || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function getConfClass(conf) {
  if (conf >= 0.8) return "high";
  if (conf >= 0.5) return "med";
  return "low";
}

function formatTime(isoString) {
  if (!isoString) return "—";
  const d = new Date(isoString + "Z");
  return d.toLocaleString();
}

export default ScanLogs;
