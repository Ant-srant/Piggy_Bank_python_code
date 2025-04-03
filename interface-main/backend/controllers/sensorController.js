const createConnection = require('../database');

// Retrieve the latest sensor logs
exports.getSensorLogs = async (req, res) => {
  let limit = parseInt(req.query.limit, 10);
  if (isNaN(limit) || limit <= 0) {
    limit = 10; // default value
  }
  try {
    const connection = await createConnection();
    const query = `SELECT * FROM sensor_logs ORDER BY log_timestamp DESC LIMIT ${limit}`;
    const [logs] = await connection.query(query);
    await connection.end();
    res.json(logs);
  } catch (error) {
    // console.error('[getSensorLogs] Error getting sensor logs:', error);
    res.status(500).json({ error: 'Server error' });
  }
};
