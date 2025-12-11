import React from 'react';
import RadarDisplay from './components/RadarDisplay.jsx';
import FrequencyPulse from './components/FrequencyPulse.jsx';
import ControlPanel from './components/ControlPanel.jsx';
import StatusIndicators from './components/StatusIndicators.jsx';
import JammingControl from './components/JammingControl.jsx';
import SpoofingControl from './components/SpoofingControl.jsx';
import FrequencyWaterfall from './components/FrequencyWaterfall.jsx';
import SystemLogs from './components/SystemLogs.jsx';
import { DroneSystemProvider } from './context/DroneSystemContext.jsx';

const App = () => {
  return (
    <DroneSystemProvider>
      <div className="min-h-screen bg-navy text-white p-3">
        <ControlPanel />
        <div className="grid grid-cols-1 lg:grid-cols-[1.6fr_1fr] gap-3 mt-3">
          <div className="flex flex-col gap-3">
            <div className="h-[400px]">
              <RadarDisplay />
            </div>
            <div className="h-[600px]">
              <FrequencyPulse />
            </div>
          </div>
          <div className="flex flex-col gap-3">
            <StatusIndicators />
            <JammingControl />
            <SpoofingControl />
            <div className="h-[450px]">
              <FrequencyWaterfall />
            </div>
            <div className="h-[400px]">
              <SystemLogs />
            </div>
          </div>
        </div>
      </div>
    </DroneSystemProvider>
  );
};

export default App;

