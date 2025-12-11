import cron from 'node-cron';
import { addLog } from './logger.js';
import { systemState } from '../models/store.js';

export const droneDetector = {
  task: null,
  start(io) {
    if (this.task) return;
    this.task = cron.schedule('*/1 * * * * *', () => {
      // every second emit detection status heartbeat
      const detection = systemState.lastDetection || { detected: false, confidence: 0, signalDetected: false };
      io.emit('detectionHeartbeat', detection);
    });

    // periodic status log
    cron.schedule('*/30 * * * * *', () => {
      const entry = addLog('System heartbeat', 'info', 'system');
      io.emit('newLog', entry);
    });
  },
  stop() {
    if (this.task) this.task.stop();
    this.task = null;
  }
};

