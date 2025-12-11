export const radarState = {
  targets: [],
  spectrum: [],
  lastUpdated: null
};

export const sensorState = {
  readings: [],
  lastUpdated: null
};

export const logsState = {
  entries: []
};

export const systemState = {
  jammingActive: false,
  spoofingActive: false,
  spoofTarget: 'None',
  connectionStatus: 'connected',
  lastDetection: null
};

