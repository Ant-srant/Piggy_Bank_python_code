import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

function SensorsPage() {
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState(null);
  const navigate = useNavigate();
  const token = localStorage.getItem('token');

  useEffect(() => {
    if (!token) {
      navigate('/auth');
      return;
    }
    fetchLogs();
  }, [navigate, token]);

  const fetchLogs = async () => {
    try {
      const res = await fetch('http://localhost:3001/api/sensors/logs?limit=10');
      if (!res.ok) {
        throw new Error('Failed to fetch sensor logs');
      }
      const data = await res.json();
      setLogs(data);
      console.log('[SensorsPage] Logs:', data);
    } catch (err) {
      console.error('[SensorsPage] Error:', err);
      setError('Failed to load sensor data');
    }
  };

  return (
    <div className="container mt-4">
      <h2>Sensor Logs</h2>
      {error && <div className="alert alert-danger">{error}</div>}
      <table className="table table-bordered mt-3">
        <thead>
          <tr>
            <th>Sensor ID</th>
            <th>Raw Data</th>
            <th>Log Data</th>
            <th>Timestamp</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((log) => (
            <tr key={log.sensor_id}>
              <td>{log.sensor_id}</td>
              <td>{log.raw_data}</td>
              <td>{JSON.stringify(log.sensor_data)}</td>
              <td>{new Date(log.log_timestamp).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <button className="btn btn-primary" onClick={() => navigate('/dashboard')}>
        Back to Dashboard
      </button>
    </div>
  );
}

export default SensorsPage;
