import { logsState } from '../models/store.js';

export const getRecentLogs = (_req, res) => {
  res.json({ logs: logsState.entries.slice(-200).reverse() });
};

