const express = require('express');
const router = express.Router();
const { getSensorLogs, createSensorLog } = require('../controllers/sensorController');

// GET /api/sensors/logs?limit=10
router.get('/logs', getSensorLogs);

module.exports = router;
