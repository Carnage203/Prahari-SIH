import express from 'express';
import http from 'http';
import cors from 'cors';
import helmet from 'helmet';
import dotenv from 'dotenv';
import { Server as SocketIOServer } from 'socket.io';
import radarRoutes from './routes/radar.js';
import sensorRoutes from './routes/sensors.js';
import logRoutes from './routes/logs.js';
import controlRoutes from './routes/control.js';
import { initSocket } from './websocket/socketHandler.js';
import { radarSimulator } from './services/radarSimulator.js';
import { signalProcessor } from './services/signalProcessor.js';
import { droneDetector } from './services/droneDetector.js';

dotenv.config();

const app = express();
const server = http.createServer(app);
const io = new SocketIOServer(server, {
  cors: { origin: process.env.FRONTEND_ORIGIN || '*', methods: ['GET', 'POST'] }
});

app.use(express.json());
app.use(cors({ origin: process.env.FRONTEND_ORIGIN || '*', credentials: true }));
app.use(helmet({ crossOriginResourcePolicy: false }));

app.use('/api/radar', radarRoutes);
app.use('/api/sensors', sensorRoutes);
app.use('/api/logs', logRoutes);
app.use('/api', controlRoutes);

app.get('/health', (_req, res) => res.json({ status: 'ok' }));

initSocket(io);
radarSimulator.start(io);
signalProcessor.start(io);
droneDetector.start(io);

const port = process.env.PORT || 4000;
server.listen(port, () => {
  console.log(`Anti-Drone backend running on port ${port}`);
});

