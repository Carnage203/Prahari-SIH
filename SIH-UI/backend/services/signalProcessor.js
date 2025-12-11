import dayjs from 'dayjs';
import { radarState, systemState } from '../models/store.js';
import { addLog } from './logger.js';

const FREQUENCY_BINS = 32;
const INTERVAL_MS = 500;

const buildSpectrum = () => {
  const spectrum = [];
  for (let i = 0; i < FREQUENCY_BINS; i += 1) {
    const base = Math.sin((Date.now() / 500 + i) / 5) * 15 + 50;
    const amplitude = Math.max(0, Math.min(100, base + Math.random() * 20));
    spectrum.push({
      frequency: 100 + i * 25,
      amplitude: Number(amplitude.toFixed(2)),
      timestamp: dayjs().toISOString()
    });
  }
  return spectrum;
};

export const signalProcessor = {
  interval: null,
  start(io) {
    if (this.interval) return;
    this.interval = setInterval(() => {
      radarState.spectrum = buildSpectrum();
      radarState.lastUpdated = dayjs().toISOString();

      const strongSignal = radarState.spectrum.some((b) => b.amplitude > 90);
      if (strongSignal) {
        const entry = addLog('High frequency spike observed', 'warning', 'signal');
        io.emit('newLog', entry);
      }

      io.emit('radarUpdate', radarState.targets);
      io.emit('frequencyUpdate', radarState.spectrum);
      io.emit('jammingStatus', { active: systemState.jammingActive, power: systemState.jammingPower ?? 35 });
      io.emit('spoofingStatus', { active: systemState.spoofingActive, target: systemState.spoofTarget });
    }, INTERVAL_MS);

    addLog('Signal processor started', 'info', 'signal');
  },
  stop() {
    if (this.interval) clearInterval(this.interval);
    this.interval = null;
  }
};

