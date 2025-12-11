import { Router } from 'express';
import { getRecentLogs } from '../controllers/logController.js';

const router = Router();
router.get('/recent', getRecentLogs);

export default router;

