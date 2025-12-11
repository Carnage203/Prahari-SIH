import { systemState } from '../models/store.js';
import { addLog } from '../services/logger.js';

export const initSocket = (io) => {
  io.on('connection', (socket) => {
    addLog(`Client connected: ${socket.id}`, 'info', 'socket');
    socket.emit('jammingStatus', { active: systemState.jammingActive, power: systemState.jammingPower ?? 35 });
    socket.emit('spoofingStatus', { active: systemState.spoofingActive, target: systemState.spoofTarget });

    socket.on('toggleJamming', (payload) => {
      systemState.jammingActive = Boolean(payload?.active);
      systemState.jammingPower = Math.max(0, Math.min(100, Number(payload?.power ?? systemState.jammingPower ?? 35)));
      io.emit('jammingStatus', { active: systemState.jammingActive, power: systemState.jammingPower });
      addLog(`Jamming ${systemState.jammingActive ? 'enabled' : 'disabled'}`, 'info', 'control');
    });

    socket.on('toggleSpoofing', (payload) => {
      systemState.spoofingActive = Boolean(payload?.active);
      systemState.spoofTarget = payload?.target || systemState.spoofTarget || 'None';
      io.emit('spoofingStatus', { active: systemState.spoofingActive, target: systemState.spoofTarget });
      addLog(`Spoofing ${systemState.spoofingActive ? 'enabled' : 'disabled'} (${systemState.spoofTarget})`, 'info', 'control');
    });

    socket.on('disconnect', () => {
      addLog(`Client disconnected: ${socket.id}`, 'info', 'socket');
    });
  });
};

