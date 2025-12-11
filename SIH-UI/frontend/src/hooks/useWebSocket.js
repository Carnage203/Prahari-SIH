import { useEffect, useRef, useState } from 'react';
import { createSocket } from '../services/websocket';

export const useWebSocket = (handlers) => {
  const socketRef = useRef(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const socket = createSocket();
    socketRef.current = socket;

    socket.on('connect', () => setConnected(true));
    socket.on('disconnect', () => setConnected(false));

    Object.entries(handlers || {}).forEach(([event, fn]) => {
      if (typeof fn === 'function') socket.on(event, fn);
    });

    return () => {
      Object.entries(handlers || {}).forEach(([event, fn]) => {
        if (typeof fn === 'function') socket.off(event, fn);
      });
      socket.disconnect();
    };
  }, []);

  return { socket: socketRef.current, connected };
};

