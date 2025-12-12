from apscheduler.schedulers.background import BackgroundScheduler
from services import logger
from models import store

add_log = logger.add_log
system_state = store.system_state

class DroneDetector:
    def __init__(self):
        self.scheduler = None
        self.io = None

    def _heartbeat(self):
        if not self.io:
            return
        detection = system_state.get('lastDetection') or {'detected': False, 'confidence': 0, 'signalDetected': False}
        self.io.emit('detectionHeartbeat', detection)

    def _status_log(self):
        if not self.io:
            return
        entry = add_log('System heartbeat', 'info', 'system')
        self.io.emit('newLog', entry)

    def start(self, io):
        if self.scheduler:
            return
        self.io = io
        self.scheduler = BackgroundScheduler()
        # every second emit detection status heartbeat
        self.scheduler.add_job(self._heartbeat, 'interval', seconds=1)
        # periodic status log
        self.scheduler.add_job(self._status_log, 'interval', seconds=30)
        self.scheduler.start()

    def stop(self):
        if self.scheduler:
            self.scheduler.shutdown()
        self.scheduler = None

drone_detector = DroneDetector()

