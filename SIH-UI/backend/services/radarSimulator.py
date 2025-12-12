import uuid
import random
import eventlet
from datetime import datetime
from models import store
from services import logger

radar_state = store.radar_state
sensor_state = store.sensor_state
system_state = store.system_state
add_log = logger.add_log

MAX_DISTANCE = 300
TARGET_LIMIT = 5
INTERVAL_MS = 500

def random_target():
    angle = random.random() * 360
    distance = random.random() * MAX_DISTANCE
    speed = 5 + random.random() * 25
    altitude = 20 + random.random() * 180
    return {
        'id': str(uuid.uuid4()),
        'angle': round(angle, 2),
        'distance': round(distance, 1),
        'speed': round(speed, 2),
        'altitude': round(altitude, 1),
        'type': 'fast' if speed > 18 else 'hover',
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }

def build_sensor_reading(label):
    return {
        'sensorType': label,
        'ots': round(random.random() * 0.2 + 0.8, 2),
        'conn': random.random() > 0.05,
        'rconn': random.random() > 0.08,
        'audio': random.random() > 0.5,
        'status': 'OK' if random.random() > 0.2 else 'WARN',
        'weight': round(random.random() * 0.5 + 0.5, 2),
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }

sensors = ['Radar', 'Frrra', 'Vcom', 'Mopa', 'Audio']

class RadarSimulator:
    def __init__(self):
        self.running = False
        self.io = None

    def _run_cycle(self):
        while self.running and self.io:
            target_count = random.randint(0, TARGET_LIMIT)
            radar_state['targets'] = [random_target() for _ in range(target_count)]
            radar_state['lastUpdated'] = datetime.utcnow().isoformat() + 'Z'

            sensor_state['readings'] = [build_sensor_reading(sensor) for sensor in sensors]
            sensor_state['lastUpdated'] = radar_state['lastUpdated']

            # signal detection probability based on any targets
            signal_detected = target_count > 0 and random.random() > 0.2
            system_state['lastDetection'] = {
                'detected': signal_detected and any(t['speed'] >= 5 and t['speed'] <= 25 for t in radar_state['targets']),
                'confidence': round(random.random(), 2),
                'signalDetected': signal_detected,
                'timestamp': radar_state['lastUpdated']
            }

            if system_state['lastDetection']['detected']:
                entry = add_log('Drone signature detected', 'alert', 'detector')
                self.io.emit('newLog', entry)
                self.io.emit('droneDetected', system_state['lastDetection'])

            self.io.emit('radarUpdate', radar_state['targets'])
            self.io.emit('sensorUpdate', sensor_state['readings'])
            self.io.emit('signalDetected', {'signalDetected': signal_detected})

            eventlet.sleep(INTERVAL_MS / 1000.0)

    def start(self, io):
        if self.running:
            return
        self.io = io
        self.running = True
        eventlet.spawn(self._run_cycle)
        add_log('Radar simulator started', 'info', 'simulator')

    def stop(self):
        self.running = False

radar_simulator = RadarSimulator()

