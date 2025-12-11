import React from 'react';
import { Area, AreaChart, ResponsiveContainer, Tooltip, YAxis, XAxis } from 'recharts';
import { useRadarData } from '../hooks/useRadarData.js';

const FrequencyPulse = () => {
  const { spectrum } = useRadarData();
  return (
    <div className="panel h-full flex flex-col">
      <h3 className="text-lg font-semibold mb-2 text-matrix">Frequency Pulse</h3>
      <div className="flex-1 min-h-0">
        <ResponsiveContainer>
          <AreaChart data={spectrum}>
            <defs>
              <linearGradient id="freq" x1="0" x2="0" y1="0" y2="1">
                <stop offset="5%" stopColor="#00ff00" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#00ff00" stopOpacity={0.1} />
              </linearGradient>
            </defs>
            <XAxis dataKey="frequency" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" domain={[0, 100]} />
            <Tooltip />
            <Area type="monotone" dataKey="amplitude" stroke="#00ff00" fillOpacity={1} fill="url(#freq)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-3 h-16 bg-slate-900 border border-slate-700 rounded overflow-hidden relative">
        <div className="absolute inset-0 opacity-80">
          <div
            className="grid h-full"
            style={{ gridTemplateColumns: `repeat(${Math.max(1, spectrum.length)}, minmax(0, 1fr))` }}
          >
            {spectrum.map((b) => (
              <div
                key={b.frequency}
                className="h-full"
                style={{
                  background: `linear-gradient(to top, rgba(255,0,0,${b.amplitude / 120}), rgba(0,255,0,${
                    b.amplitude / 120
                  }))`
                }}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default FrequencyPulse;

