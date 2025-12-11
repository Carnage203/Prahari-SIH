import React from 'react';
import { useDroneSystem } from '../context/DroneSystemContext.jsx';

const SpoofingControl = () => {
  const { spoofing, toggleSpoofing } = useDroneSystem();

  return (
    <div className="panel">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-red-300">Spoofing</h3>
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            className="hidden"
            checked={spoofing.active}
            onChange={(e) => toggleSpoofing(e.target.checked)}
          />
          <div
            className={`w-12 h-6 rounded-full transition ${
              spoofing.active ? 'bg-red-500 shadow-glow' : 'bg-slate-600'
            }`}
          >
            <div
              className={`h-6 w-6 bg-white rounded-full transform transition ${
                spoofing.active ? 'translate-x-6' : 'translate-x-0'
              }`}
            />
          </div>
        </label>
      </div>
      <p className="text-sm text-slate-400 mt-1">{spoofing.active ? 'ACTIVE' : 'STANDBY'}</p>
      <p className="text-xs text-slate-500 mt-2"></p>
    </div>
  );
};

export default SpoofingControl;

