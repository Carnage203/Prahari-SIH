import { useDroneSystem } from '../context/DroneSystemContext.jsx';

export const useSensorData = () => {
  const { sensors } = useDroneSystem();
  return sensors;
};

