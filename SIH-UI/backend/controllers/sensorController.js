import { sensorState } from '../models/store.js';

export const getSensorReadings = (_req, res) => {
  res.json({
    readings: sensorState.readings,
    lastUpdated: sensorState.lastUpdated
  });
};

