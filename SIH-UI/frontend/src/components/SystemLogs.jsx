import React, { useEffect, useRef } from 'react';
import { useDroneSystem } from '../context/DroneSystemContext.jsx';
import { formatISTTime } from '../utils/timeUtils.js';

const levelColor = (level) => {
  if (level === 'alert') return 'text-red-400';
  if (level === 'warning') return 'text-yellow-300';
  return 'text-slate-200';
};

const SystemLogs = () => {
  const { logs } = useDroneSystem();
  const listRef = useRef(null);

  useEffect(() => {
    const node = listRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [logs]);

  return (
    <div className="panel h-64 flex flex-col">
      <div className="flex justify-between items-center mb-2">
        <h3 className="font-semibold">System Logs</h3>
        <span className="text-xs text-slate-400">Auto-scroll</span>
      </div>
      <div ref={listRef} className="flex-1 overflow-y-auto space-y-1">
        {logs.map((log, idx) => (
          <div key={idx} className="text-xs font-mono">
            <span className="text-slate-500 mr-2">{formatISTTime(log.timestamp)}</span>
            <span className={`${levelColor(log.level)} mr-2`}>{log.level?.toUpperCase?.()}</span>
            <span className="text-slate-100">{log.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SystemLogs;

