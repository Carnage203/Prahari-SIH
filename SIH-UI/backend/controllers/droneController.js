import { systemState } from '../models/store.js';

export const getDetectionStatus = (_req, res) => {
  res.json({
    detected: Boolean(systemState.lastDetection?.detected),
    confidence: systemState.lastDetection?.confidence ?? 0,
    signalDetected: Boolean(systemState.lastDetection?.signalDetected),
    lastUpdated: systemState.lastDetection?.timestamp ?? null
  });
};

export const toggleJamming = (req, res) => {
  const { active, power } = req.body;
  systemState.jammingActive = Boolean(active);
  systemState.jammingPower = Math.max(0, Math.min(100, Number(power ?? systemState.jammingPower ?? 35)));
  res.json({ jammingActive: systemState.jammingActive, jammingPower: systemState.jammingPower });
};

export const toggleSpoofing = (req, res) => {
  const { active, target } = req.body;
  systemState.spoofingActive = Boolean(active);
  systemState.spoofTarget = target || systemState.spoofTarget || 'None';
  res.json({ spoofingActive: systemState.spoofingActive, spoofTarget: systemState.spoofTarget });
};

