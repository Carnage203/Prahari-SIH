"""
UDP Receiver Service - Reads real RSSI data from radar.py source
This service connects to the same UDP port that radar.py uses
"""
import socket
import json
import time
import eventlet
from collections import deque
from datetime import datetime
from models import store
from services import logger

radar_state = store.radar_state
system_state = store.system_state
add_log = logger.add_log

# UDP Configuration (same as radar.py)
BIND_IP = ""
UDP_PORT = 5005
MAX_POINTS = 400
BURST_THRESHOLD_DB = -90

class UDPReceiver:
    def __init__(self):
        self.running = False
        self.sock = None
        self.data = deque(maxlen=MAX_POINTS)
        self.current_rssi_value = -120
        self.io = None

    def _setup_socket(self):
        """Setup UDP socket to receive packets"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind((BIND_IP, UDP_PORT))
            self.sock.settimeout(0.1)
            self.sock.setblocking(False)
            add_log(f'UDP receiver listening on port {UDP_PORT}', 'info', 'udp')
            return True
        except Exception as e:
            add_log(f'Failed to setup UDP socket: {str(e)}', 'error', 'udp')
            return False

    def _recv_packets(self):
        """Receive UDP packets and update current RSSI"""
        if not self.sock:
            return

        while True:
            try:
                raw, addr = self.sock.recvfrom(1024)
            except (socket.timeout, BlockingIOError, OSError):
                break

            try:
                pkt = json.loads(raw.decode("utf-8"))
                ts = float(pkt.get("ts", time.time()))
                rssi = float(pkt.get("rssi", -120))

                # Store RSSI data
                self.data.append((ts, rssi))
                self.current_rssi_value = rssi

                # Log bursts
                if rssi > BURST_THRESHOLD_DB:
                    add_log(f'RSSI burst detected: {rssi:.1f} dBm', 'alert', 'udp')

            except Exception as e:
                pass

    def _convert_rssi_to_targets(self, rssi, sweep_angle):
        """Convert RSSI value to radar target format"""
        if rssi <= BURST_THRESHOLD_DB:
            return []

        # Convert RSSI to distance (inverse relationship)
        # RSSI range: -164 to -20, map to distance 0-300
        max_rssi = -20
        min_rssi = -164
        normalized = (rssi - min_rssi) / (max_rssi - min_rssi)
        distance = (1 - normalized) * 300  # Invert so stronger signal = closer

        # Convert sweep angle to degrees
        angle_deg = (sweep_angle * 180 / 3.14159) % 360

        # Estimate speed based on RSSI variation
        if len(self.data) > 1:
            recent_rssi = [d[1] for d in list(self.data)[-5:]]
            rssi_variance = max(recent_rssi) - min(recent_rssi) if recent_rssi else 0
            speed = 5 + min(rssi_variance * 2, 25)
        else:
            speed = 15

        target = {
            'id': f'rssi_{int(time.time() * 1000)}',
            'angle': round(angle_deg, 2),
            'distance': round(max(10, distance), 1),
            'speed': round(speed, 2),
            'altitude': round(50 + (rssi + 120) * 2, 1),
            'type': 'fast' if speed > 18 else 'hover',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'rssi': round(rssi, 1)
        }

        return [target]

    def _convert_rssi_to_spectrum(self):
        """Convert RSSI time series to frequency spectrum"""
        if len(self.data) < 20:
            # Return blank spectrum (amplitude 0) when no real data available
            return [{'frequency': 100 + i * 25, 'amplitude': 0, 'timestamp': datetime.utcnow().isoformat() + 'Z'} 
                   for i in range(32)]

        # Get recent RSSI values
        timestamps = [d[0] for d in self.data]
        rssi_vals = [d[1] for d in self.data]

        # Calculate sampling rate
        if len(timestamps) > 1:
            dt_arr = [timestamps[i+1] - timestamps[i] for i in range(len(timestamps)-1) if timestamps[i+1] > timestamps[i]]
            dt = sorted(dt_arr)[len(dt_arr)//2] if dt_arr else 0.1
            fs = 1.0 / dt if dt > 0 else 10.0
        else:
            fs = 10.0

        # Normalize RSSI values
        if len(rssi_vals) > 0:
            mean_rssi = sum(rssi_vals) / len(rssi_vals)
            normalized = [r - mean_rssi for r in rssi_vals]
        else:
            normalized = [0] * len(rssi_vals)

        # Create frequency bins (32 bins like original)
        FREQUENCY_BINS = 32
        spectrum = []
        
        # Simple FFT-like spectrum from RSSI variation
        for i in range(FREQUENCY_BINS):
            freq = 100 + i * 25
            # Use RSSI variation pattern to create spectrum
            if len(normalized) > i:
                base_amp = abs(normalized[i % len(normalized)]) * 10
            else:
                base_amp = 0  # Blank when no data
            
            # Add some variation based on current RSSI
            if self.current_rssi_value > BURST_THRESHOLD_DB:
                amplitude = min(100, base_amp + 30)
            else:
                amplitude = max(0, min(100, base_amp))
            
            spectrum.append({
                'frequency': freq,
                'amplitude': round(amplitude, 2),
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            })

        return spectrum

    def _run_cycle(self):
        """Main processing loop"""
        while self.running and self.io:
            # Receive UDP packets
            self._recv_packets()

            # Only process if we have RECENT real data (within last 1 second)
            # This ensures we only show data when UDP is actively sending
            current_time = time.time()
            has_real_data = False
            if len(self.data) > 0:
                # Check if we have data from the last 1 second
                recent_data = [d for d in self.data if current_time - d[0] < 1.0]
                has_real_data = len(recent_data) > 0
                
                # Also check if current_rssi_value was updated recently
                # If no packets received in this cycle, it means UDP is quiet
                if not has_real_data:
                    # Reset to default when no recent data
                    self.current_rssi_value = -120
            
            if has_real_data:
                # Update radar state with real data
                sweep_angle = (time.time() * 1.6) % (2 * 3.14159)  # Same sweep speed as radar.py
                
                # Convert RSSI to targets
                targets = self._convert_rssi_to_targets(self.current_rssi_value, sweep_angle)
                radar_state['targets'] = targets
                
                # Convert RSSI to frequency spectrum
                radar_state['spectrum'] = self._convert_rssi_to_spectrum()
            else:
                # No real data - send blank/empty data
                radar_state['targets'] = []
                radar_state['spectrum'] = [{'frequency': 100 + i * 25, 'amplitude': 0, 'timestamp': datetime.utcnow().isoformat() + 'Z'} 
                                         for i in range(32)]
            
            radar_state['lastUpdated'] = datetime.utcnow().isoformat() + 'Z'

            # Update detection state (only if we have real data)
            if has_real_data:
                signal_detected = self.current_rssi_value > BURST_THRESHOLD_DB
                system_state['lastDetection'] = {
                    'detected': signal_detected,
                    'confidence': min(1.0, (self.current_rssi_value + 164) / 144) if signal_detected else 0.0,
                    'signalDetected': signal_detected,
                    'timestamp': radar_state['lastUpdated']
                }
            else:
                # No real data - blank detection state
                system_state['lastDetection'] = {
                    'detected': False,
                    'confidence': 0.0,
                    'signalDetected': False,
                    'timestamp': radar_state['lastUpdated']
                }
                signal_detected = False

            # Update sensors based on RSSI signal quality (only if we have real data)
            from models import store as model_store
            sensor_state = model_store.sensor_state
            
            if has_real_data:
                signal_quality = max(0, min(1, (self.current_rssi_value + 164) / 144))  # Normalize -164 to -20
                sensor_state['readings'] = [
                    {
                        'sensorType': 'Radar',
                        'ots': round(0.8 + signal_quality * 0.2, 2),
                        'conn': True,
                        'rconn': signal_quality > 0.3,
                        'audio': signal_detected,
                        'status': 'OK' if signal_quality > 0.5 else 'WARN',
                        'weight': round(0.5 + signal_quality * 0.5, 2),
                        'timestamp': datetime.utcnow().isoformat() + 'Z'
                    },
                    {
                        'sensorType': 'RSSI',
                        'ots': round(signal_quality, 2),
                        'conn': True,
                        'rconn': True,
                        'audio': signal_detected,
                        'status': 'OK' if signal_quality > 0.3 else 'WARN',
                        'weight': round(signal_quality, 2),
                        'timestamp': datetime.utcnow().isoformat() + 'Z'
                    }
                ]
            else:
                # No real data - minimal sensor readings
                sensor_state['readings'] = [
                    {
                        'sensorType': 'Radar',
                        'ots': 0.0,
                        'conn': False,
                        'rconn': False,
                        'audio': False,
                        'status': 'OFF',
                        'weight': 0.0,
                        'timestamp': datetime.utcnow().isoformat() + 'Z'
                    },
                    {
                        'sensorType': 'RSSI',
                        'ots': 0.0,
                        'conn': False,
                        'rconn': False,
                        'audio': False,
                        'status': 'OFF',
                        'weight': 0.0,
                        'timestamp': datetime.utcnow().isoformat() + 'Z'
                    }
                ]
            sensor_state['lastUpdated'] = datetime.utcnow().isoformat() + 'Z'

            # Emit updates to frontend
            if self.io:
                # Force blank spectrum when no real data
                if not has_real_data:
                    # Ensure spectrum is completely blank
                    blank_spectrum = [{'frequency': 100 + i * 25, 'amplitude': 0, 'timestamp': datetime.utcnow().isoformat() + 'Z'} 
                                     for i in range(32)]
                    radar_state['spectrum'] = blank_spectrum
                    spectrum_to_emit = blank_spectrum
                else:
                    spectrum_to_emit = radar_state['spectrum']
                
                # Emit blank/real data
                self.io.emit('radarUpdate', radar_state['targets'])
                self.io.emit('frequencyUpdate', spectrum_to_emit)
                self.io.emit('sensorUpdate', sensor_state['readings'])
                self.io.emit('signalDetected', {'signalDetected': signal_detected})
                
                if signal_detected:
                    self.io.emit('droneDetected', system_state['lastDetection'])
                    entry = add_log(f'Signal detected: RSSI {self.current_rssi_value:.1f} dBm', 'alert', 'detector')
                    self.io.emit('newLog', entry)

            eventlet.sleep(0.1)  # 100ms update rate

    def start(self, io):
        """Start UDP receiver service"""
        if self.running:
            return
        
        if not self._setup_socket():
            add_log('UDP receiver failed to start', 'error', 'udp')
            return
        
        # Initialize with blank data
        radar_state['targets'] = []
        radar_state['spectrum'] = [{'frequency': 100 + i * 25, 'amplitude': 0, 'timestamp': datetime.utcnow().isoformat() + 'Z'} 
                                 for i in range(32)]
        
        # Emit initial blank state
        if io:
            io.emit('radarUpdate', [])
            io.emit('frequencyUpdate', radar_state['spectrum'])
        
        self.io = io
        self.running = True
        eventlet.spawn(self._run_cycle)
        add_log('UDP receiver started - listening for real RSSI data', 'info', 'udp')

    def stop(self):
        """Stop UDP receiver service"""
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        self.sock = None

udp_receiver = UDPReceiver()

