import { Router } from 'express';
import { getCurrentRadar } from '../controllers/radarController.js';

const router = Router();
router.get('/current', getCurrentRadar);

export default router;

