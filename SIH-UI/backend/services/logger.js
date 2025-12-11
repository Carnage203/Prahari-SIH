import dayjs from 'dayjs';
import { logsState } from '../models/store.js';

export const addLog = (message, level = 'info', system = 'core') => {
  const entry = {
    timestamp: dayjs().toISOString(),
    message,
    level,
    system
  };
  logsState.entries.push(entry);
  if (logsState.entries.length > 1000) logsState.entries.shift();
  return entry;
};

