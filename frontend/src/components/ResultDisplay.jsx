import "./ResultDisplay.css";

function ResultDisplay({ result }) {
  if (!result) return null;

  if (!result.success) {
    return (
      <div className="result-card no-plate">
        <div className="result-icon warning">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
        </div>
        <p className="no-plate-text">{result.message}</p>
      </div>
    );
  }

  return (
    <div className="results">
      {result.plates.map((plate, index) => (
        <div key={index} className="result-card">
          {/* Plate Number - Hero */}
          <div className="plate-hero">
            <span className="plate-label">License Plate</span>
            <div className="plate-number">{plate.plate}</div>
            {plate.raw_text !== plate.plate && (
              <span className="raw-text">Raw OCR: {plate.raw_text}</span>
            )}
          </div>

          {/* Confidence Meters */}
          <div className="confidence-grid">
            <div className="confidence-item">
              <div className="confidence-header">
                <span>Detection</span>
                <span className="confidence-value">
                  {(plate.detection_confidence * 100).toFixed(1)}%
                </span>
              </div>
              <div className="confidence-bar">
                <div
                  className="confidence-fill detection"
                  style={{ width: `${plate.detection_confidence * 100}%` }}
                />
              </div>
            </div>
            <div className="confidence-item">
              <div className="confidence-header">
                <span>OCR</span>
                <span className="confidence-value">
                  {(plate.ocr_confidence * 100).toFixed(1)}%
                </span>
              </div>
              <div className="confidence-bar">
                <div
                  className="confidence-fill ocr"
                  style={{ width: `${plate.ocr_confidence * 100}%` }}
                />
              </div>
            </div>
          </div>

          {/* Vehicle Status */}
          {plate.vehicle && (
            <div className="vehicle-status">
              <div className="status-header">
                <span className="status-label">Parking Status</span>
                <span className={`status-badge ${plate.vehicle.status.toLowerCase()}`}>
                  {plate.vehicle.status}
                </span>
              </div>
              <div className="status-details">
                {plate.vehicle.time_in && (
                  <div className="status-row">
                    <span>Time In</span>
                    <span className="mono">{formatTime(plate.vehicle.time_in)}</span>
                  </div>
                )}
                {plate.vehicle.time_out && (
                  <div className="status-row">
                    <span>Time Out</span>
                    <span className="mono">{formatTime(plate.vehicle.time_out)}</span>
                  </div>
                )}
                <div className="status-row">
                  <span>Scans</span>
                  <span className="mono">{plate.vehicle.scan_count || 1}</span>
                </div>
              </div>
            </div>
          )}

          {/* Bounding Box Info */}
          <div className="bbox-info">
            <span className="bbox-label">BBox</span>
            <span className="mono">
              [{plate.bbox.join(", ")}]
            </span>
          </div>
        </div>
      ))}
    </div>
  );
}

function formatTime(isoString) {
  if (!isoString) return "—";
  const d = new Date(isoString + "Z");
  return d.toLocaleString();
}

export default ResultDisplay;
