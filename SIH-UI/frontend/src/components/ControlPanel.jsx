import React, { useState, useEffect } from 'react';
import { RefreshCcw } from 'lucide-react';
import { useDroneSystem } from '../context/DroneSystemContext.jsx';
import { getCurrentISTTime } from '../utils/timeUtils.js';

const locations = ['Rakshak', 'Sentinel', 'Guardian'];

const ControlPanel = () => {
  const [location, setLocation] = useState('Rakshak');
  const [currentTime, setCurrentTime] = useState(getCurrentISTTime());
  const { connected } = useDroneSystem();

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentTime(getCurrentISTTime());
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="panel flex items-center justify-between">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className="flex gap-1">
            <span className="w-3 h-3 rounded-full bg-red-500" />
            <span className="w-3 h-3 rounded-full bg-yellow-400" />
            <span className="w-3 h-3 rounded-full bg-green-500" />
          </span>
          <h2 className="text-xl font-semibold">Anti Drone System</h2>
        </div>
        <p className="text-xs text-slate-400">Location</p>
        <select
          className="bg-slate-900 border border-slate-700 rounded px-2 py-1 mt-1"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
        >
          {locations.map((loc) => (
            <option key={loc}>{loc}</option>
          ))}
        </select>
      </div>
      <div className="flex items-center gap-4">
        <button
          className="p-2 rounded bg-slate-800 border border-slate-700 hover:border-slate-500"
          onClick={() => window.location.reload()}
        >
          <RefreshCcw size={18} />
        </button>
        <div className="text-right">
          <p className="text-xs text-slate-400">IST</p>
          <p className="font-mono">{currentTime}</p>
          <p className={`text-xs ${connected ? 'text-green-400' : 'text-red-400'}`}>
            {connected ? 'Connected' : 'Disconnected'}
          </p>
        </div>
      </div>
    </div>
  );
};

export default ControlPanel;

