import React from 'react';
import { useDroneSystem } from '../context/DroneSystemContext.jsx';
import { Radar } from 'lucide-react';

const StatusBox = ({ label, active }) => (
  <div className={`panel flex items-center justify-between ${active ? 'shadow-glow border-green-500' : ''}`}>
    <span className="text-sm text-slate-300">{label}</span>
    <span className={`text-2xl font-bold ${active ? 'text-green-400' : 'text-slate-500'}`}>{active ? 'YES' : 'NO'}</span>
  </div>
);

const StatusIndicators = () => {
  const { detection } = useDroneSystem();
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <Radar className="text-green-400" size={20} />
        <h3 className="font-semibold">Status Indicators</h3>
      </div>
      <StatusBox label="SIGNAL DETECTED" active={detection.signalDetected} />
      <StatusBox label="DRONE DETECTED" active={detection.detected} />
    </div>
  );
};

export default StatusIndicators;

