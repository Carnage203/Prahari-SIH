import { Router } from 'express';
import { getSensorReadings } from '../controllers/sensorController.js';

const router = Router();
router.get('/readings', getSensorReadings);

export default router;

