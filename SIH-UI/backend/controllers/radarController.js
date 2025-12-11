import { radarState } from '../models/store.js';

export const getCurrentRadar = (_req, res) => {
  res.json({
    targets: radarState.targets,
    spectrum: radarState.spectrum,
    lastUpdated: radarState.lastUpdated
  });
};

