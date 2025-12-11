import { useMemo } from 'react';
import { useDroneSystem } from '../context/DroneSystemContext.jsx';

export const useRadarData = () => {
  const { targets, spectrum, detection } = useDroneSystem();
  const stats = useMemo(() => {
    const count = targets.length;
    const avgDistance = count ? targets.reduce((a, t) => a + t.distance, 0) / count : 0;
    return { count, avgDistance: Number(avgDistance.toFixed(1)) };
  }, [targets]);
  return { targets, spectrum, detection, stats };
};

