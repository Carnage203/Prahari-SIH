import React from 'react';
import { useDroneSystem } from '../context/DroneSystemContext.jsx';

const JammingControl = () => {
  const { jamming, toggleJamming } = useDroneSystem();

  return (
    <div className="panel">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-blue-300">Jamming</h3>
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            className="hidden"
            checked={jamming.active}
            onChange={(e) => toggleJamming(e.target.checked)}
          />
          <div
            className={`w-12 h-6 rounded-full transition ${
              jamming.active ? 'bg-blue-500 shadow-glow' : 'bg-slate-600'
            }`}
          >
            <div
              className={`h-6 w-6 bg-white rounded-full transform transition ${
                jamming.active ? 'translate-x-6' : 'translate-x-0'
              }`}
            />
          </div>
        </label>
      </div>
      <p className="text-sm text-slate-400 mt-1">{jamming.active ? 'ACTIVE' : 'STANDBY'}</p>
      <p className="text-sm text-slate-400 mt-3"></p>
    </div>
  );
};

export default JammingControl;

