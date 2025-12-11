import { Router } from 'express';
import { getDetectionStatus, toggleJamming, toggleSpoofing } from '../controllers/droneController.js';

const router = Router();

router.get('/detection/status', getDetectionStatus);
router.post('/jamming/toggle', toggleJamming);
router.post('/spoofing/toggle', toggleSpoofing);

export default router;

