/**
 * Main application component
 */

import { useState, useEffect } from 'react';
import { Map } from './components/Map';
import { apiClient } from './services/api';
import { Hospital } from './types';
import './App.css';

function App() {
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadHospitals();
  }, []);

  const loadHospitals = async () => {
    try {
      setLoading(true);
      const data = await apiClient.getHospitals();
      setHospitals(data);
      setError(null);
    } catch (err) {
      setError('Failed to load hospital data. Make sure the backend is running on port 8000.');
      console.error('Error loading hospitals:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>🚑 AirMedSim: Montana Hospital Transfer Network</h1>
        <p>Interactive visualization of inter-hospital patient transfer coordination</p>
      </header>

      <div className="app-content">
        {loading && (
          <div className="loading">
            <p>Loading Montana hospital network...</p>
          </div>
        )}

        {error && (
          <div className="error">
            <p>{error}</p>
            <button onClick={loadHospitals}>Retry</button>
          </div>
        )}

        {!loading && !error && hospitals.length > 0 && (
          <>
            <div className="map-container">
              <Map hospitals={hospitals} />
            </div>

            <div className="info-panel">
              <h2>Montana Hospital Network</h2>
              <div className="stats">
                <div className="stat">
                  <span className="stat-value">{hospitals.length}</span>
                  <span className="stat-label">Total Hospitals</span>
                </div>
                <div className="stat">
                  <span className="stat-value">
                    {hospitals.filter(h => h.type === 'Acute Care Hospitals').length}
                  </span>
                  <span className="stat-label">Acute Care</span>
                </div>
                <div className="stat">
                  <span className="stat-value">
                    {hospitals.filter(h => h.type === 'Critical Access Hospitals').length}
                  </span>
                  <span className="stat-label">Critical Access</span>
                </div>
                <div className="stat">
                  <span className="stat-value">
                    {hospitals.reduce((sum, h) => sum + h.total_beds, 0)}
                  </span>
                  <span className="stat-label">Total Beds</span>
                </div>
              </div>

              <div className="legend">
                <h3>Hospital Types</h3>
                <div className="legend-item">
                  <span className="legend-marker" style={{ backgroundColor: '#ef4444' }}></span>
                  <span>Acute Care (Regional Centers)</span>
                </div>
                <div className="legend-item">
                  <span className="legend-marker" style={{ backgroundColor: '#3b82f6' }}></span>
                  <span>Critical Access (Rural)</span>
                </div>
                <div className="legend-item">
                  <span className="legend-marker" style={{ backgroundColor: '#10b981' }}></span>
                  <span>Veterans Administration</span>
                </div>
              </div>

              <div className="instructions">
                <p><strong>Click any hospital marker</strong> to view details</p>
                <p>Next: Load and visualize simulation results</p>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default App;
