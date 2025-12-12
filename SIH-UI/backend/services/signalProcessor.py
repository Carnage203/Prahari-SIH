import random
import math
import eventlet
from datetime import datetime
from models import store
from services import logger

radar_state = store.radar_state
system_state = store.system_state
add_log = logger.add_log

FREQUENCY_BINS = 32
INTERVAL_MS = 500

def build_spectrum():
    spectrum = []
    for i in range(FREQUENCY_BINS):
        base = math.sin((datetime.utcnow().timestamp() * 1000 / 500 + i) / 5) * 15 + 50
        amplitude = max(0, min(100, base + random.random() * 20))
        spectrum.append({
            'frequency': 100 + i * 25,
            'amplitude': round(amplitude, 2),
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        })
    return spectrum

class SignalProcessor:
    def __init__(self):
        self.running = False
        self.io = None

    def _run_cycle(self):
        while self.running and self.io:
            # Use spectrum from radar_state (updated by UDP receiver with real data)
            spectrum = radar_state.get('spectrum', [])
            
            # Check for strong signals in real spectrum data
            if spectrum:
                strong_signal = any(b.get('amplitude', 0) > 90 for b in spectrum)
                if strong_signal:
                    entry = add_log('High frequency spike observed', 'warning', 'signal')
                    self.io.emit('newLog', entry)

            # Emit jamming and spoofing status updates
            self.io.emit('jammingStatus', {'active': system_state['jammingActive'], 'power': system_state.get('jammingPower', 35)})
            self.io.emit('spoofingStatus', {'active': system_state['spoofingActive'], 'target': system_state['spoofTarget']})

            eventlet.sleep(INTERVAL_MS / 1000.0)

    def start(self, io):
        if self.running:
            return
        self.io = io
        self.running = True
        eventlet.spawn(self._run_cycle)
        add_log('Signal processor started', 'info', 'signal')

    def stop(self):
        self.running = False

signal_processor = SignalProcessor()

