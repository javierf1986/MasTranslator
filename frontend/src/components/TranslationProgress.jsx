import React, { useEffect, useState } from 'react';

function TranslationProgress({ jobId, onComplete }) {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const pollStatus = async () => {
      try {
        const response = await fetch(`/api/status/${jobId}`);
        const data = await response.json();
        
        setStatus(data);

        if (data.status === 'completed') {
          // Stop polling
          return;
        } else if (data.status === 'failed') {
          setError(data.error || 'Translation failed');
          return;
        }

        // Continue polling
        setTimeout(pollStatus, 2000);
      } catch (err) {
        setError(err.message);
      }
    };

    pollStatus();
  }, [jobId]);

  const handleDownload = async () => {
    window.location.href = `/api/download/${jobId}`;
  };

  if (error) {
    return (
      <div className="progress-container error">
        <h2>❌ Translation Failed</h2>
        <p>{error}</p>
        <button onClick={onComplete}>Try Again</button>
      </div>
    );
  }

  if (!status) {
    return (
      <div className="progress-container">
        <div className="spinner"></div>
        <p>Loading...</p>
      </div>
    );
  }

  if (status.status === 'completed') {
    return (
      <div className="progress-container success">
        <h2>✅ Translation Complete!</h2>
        <div className="button-group">
          <button className="download-button" onClick={handleDownload}>
            Download Translated PDF
          </button>
          <button className="secondary-button" onClick={onComplete}>
            Translate Another Document
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="progress-container">
      <h2>🔄 Translating...</h2>
      <div className="progress-bar">
        <div
          className="progress-fill"
          style={{ width: `${status.progress}%` }}
        ></div>
      </div>
      <p className="progress-text">{status.progress.toFixed(0)}%</p>
      <p className="status-message">{status.message}</p>
      <div className="spinner"></div>
    </div>
  );
}

export default TranslationProgress;
