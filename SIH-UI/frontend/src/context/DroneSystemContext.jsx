import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useWebSocket } from '../hooks/useWebSocket';
import { api } from '../services/api';

const DroneSystemContext = createContext(null);

export const DroneSystemProvider = ({ children }) => {
  const [targets, setTargets] = useState([]);
  const [spectrum, setSpectrum] = useState([]);
  const [sensors, setSensors] = useState([]);
  const [logs, setLogs] = useState([]);
  const [detection, setDetection] = useState({ detected: false, confidence: 0, signalDetected: false });
  const [jamming, setJamming] = useState({ active: false, power: 35 });
  const [spoofing, setSpoofing] = useState({ active: false, target: 'None' });

  const handlers = useMemo(
    () => ({
      radarUpdate: (data) => setTargets(data || []),
      sensorUpdate: (data) => setSensors(data || []),
      frequencyUpdate: (data) => setSpectrum(data || []),
      newLog: (entry) => setLogs((prev) => [...prev.slice(-199), entry]),
      droneDetected: (payload) => setDetection((prev) => ({ ...prev, ...payload })),
      signalDetected: (payload) => setDetection((prev) => ({ ...prev, signalDetected: payload?.signalDetected })),
      jammingStatus: (payload) => setJamming({ active: payload?.active, power: payload?.power ?? 35 }),
      spoofingStatus: (payload) => setSpoofing({ active: payload?.active, target: payload?.target || 'None' }),
      detectionHeartbeat: (payload) => setDetection((prev) => ({ ...prev, ...payload }))
    }),
    []
  );

  const { socket, connected } = useWebSocket(handlers);

  useEffect(() => {
    // initial fetch for logs and status
    api.get('/logs/recent').then((data) => setLogs(data.logs || [])).catch(() => {});
    api.get('/detection/status').then(setDetection).catch(() => {});
  }, []);

  const toggleJamming = async (active) => {
    setJamming({ active, power: 35 });
    socket?.emit('toggleJamming', { active });
    await api.post('/jamming/toggle', { active }).catch(() => {});
  };

  const toggleSpoofing = async (active) => {
    setSpoofing({ active, target: 'None' });
    socket?.emit('toggleSpoofing', { active });
    await api.post('/spoofing/toggle', { active }).catch(() => {});
  };

  const value = {
    targets,
    spectrum,
    sensors,
    logs,
    detection,
    jamming,
    spoofing,
    connected,
    toggleJamming,
    toggleSpoofing
  };

  return <DroneSystemContext.Provider value={value}>{children}</DroneSystemContext.Provider>;
};

export const useDroneSystem = () => useContext(DroneSystemContext);

