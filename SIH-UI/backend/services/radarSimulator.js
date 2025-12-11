import { v4 as uuid } from 'uuid';
import dayjs from 'dayjs';
import { radarState, sensorState, systemState } from '../models/store.js';
import { addLog } from './logger.js';

const MAX_DISTANCE = 300;
const TARGET_LIMIT = 5;
const INTERVAL_MS = 500;

const randomTarget = () => {
  const angle = Math.random() * 360;
  const distance = Math.random() * MAX_DISTANCE;
  const speed = 5 + Math.random() * 25;
  const altitude = 20 + Math.random() * 180;
  return {
    id: uuid(),
    angle: Number(angle.toFixed(2)),
    distance: Number(distance.toFixed(1)),
    speed: Number(speed.toFixed(2)),
    altitude: Number(altitude.toFixed(1)),
    type: speed > 18 ? 'fast' : 'hover',
    timestamp: dayjs().toISOString()
  };
};

const buildSensorReading = (label) => ({
  sensorType: label,
  ots: Number((Math.random() * 0.2 + 0.8).toFixed(2)),
  conn: Math.random() > 0.05,
  rconn: Math.random() > 0.08,
  audio: Math.random() > 0.5,
  status: Math.random() > 0.2 ? 'OK' : 'WARN',
  weight: Number((Math.random() * 0.5 + 0.5).toFixed(2)),
  timestamp: dayjs().toISOString()
});

const sensors = ['Radar', 'Frrra', 'Vcom', 'Mopa', 'Audio'];

const radarSimulator = {
  interval: null,
  start(io) {
    if (this.interval) return;
    this.interval = setInterval(() => {
      const targetCount = Math.floor(Math.random() * (TARGET_LIMIT + 1));
      radarState.targets = Array.from({ length: targetCount }, randomTarget);
      radarState.lastUpdated = dayjs().toISOString();

      sensorState.readings = sensors.map(buildSensorReading);
      sensorState.lastUpdated = radarState.lastUpdated;

      // signal detection probability based on any targets
      const signalDetected = targetCount > 0 && Math.random() > 0.2;
      systemState.lastDetection = {
        detected: signalDetected && radarState.targets.some((t) => t.speed >= 5 && t.speed <= 25),
        confidence: Number((Math.random()).toFixed(2)),
        signalDetected,
        timestamp: radarState.lastUpdated
      };

      if (systemState.lastDetection.detected) {
        const entry = addLog('Drone signature detected', 'alert', 'detector');
        io.emit('newLog', entry);
        io.emit('droneDetected', systemState.lastDetection);
      }

      io.emit('radarUpdate', radarState.targets);
      io.emit('sensorUpdate', sensorState.readings);
      io.emit('signalDetected', { signalDetected });
    }, INTERVAL_MS);

    addLog('Radar simulator started', 'info', 'simulator');
  },
  stop() {
    if (this.interval) clearInterval(this.interval);
    this.interval = null;
  }
};

export { radarSimulator };

