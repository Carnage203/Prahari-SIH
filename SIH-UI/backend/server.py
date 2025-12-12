import os
import eventlet
eventlet.monkey_patch()

from flask import Flask, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO
from dotenv import load_dotenv
from routes.radar import router as radar_routes
from routes.sensors import router as sensor_routes
from routes.logs import router as log_routes
from routes.control import router as control_routes
from websocket.socketHandler import init_socket
from services.udpReceiver import udp_receiver
from services.signalProcessor import signal_processor
from services.droneDetector import drone_detector

load_dotenv()

app = Flask(__name__)
CORS(app, origins=os.getenv('FRONTEND_ORIGIN', '*'), supports_credentials=True)

# Configure SocketIO with proper async mode and CORS
socketio = SocketIO(
    app,
    cors_allowed_origins=os.getenv('FRONTEND_ORIGIN', '*'),
    async_mode='eventlet',
    logger=False,
    engineio_logger=False
)

app.register_blueprint(radar_routes, url_prefix='/api/radar')
app.register_blueprint(sensor_routes, url_prefix='/api/sensors')
app.register_blueprint(log_routes, url_prefix='/api/logs')
app.register_blueprint(control_routes, url_prefix='/api')

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'backend': 'python', 'udp_receiver': 'active'})

@app.route('/api/debug/spectrum')
def debug_spectrum():
    """Debug endpoint to check current spectrum state"""
    from models import store
    return jsonify({
        'spectrum': store.radar_state.get('spectrum', []),
        'has_data': len(store.radar_state.get('targets', [])) > 0,
        'spectrum_amplitudes': [s.get('amplitude', 0) for s in store.radar_state.get('spectrum', [])]
    })

init_socket(socketio)
# Use real UDP receiver instead of simulator
udp_receiver.start(socketio)
signal_processor.start(socketio)
drone_detector.start(socketio)

if __name__ == '__main__':
    port = int(os.getenv('PORT', 4000))
    print('=' * 60)
    print('🚀 Anti-Drone Backend - Flask-SocketIO Server')
    print('=' * 60)
    print(f'⚠️  IMPORTANT: This server uses eventlet WSGI server')
    print(f'⚠️  DO NOT use uvicorn or any ASGI server!')
    print(f'✅ Run with: python server.py')
    print(f'✅ Server starting on port {port}')
    print('=' * 60)
    socketio.run(app, host='0.0.0.0', port=port, debug=False, use_reloader=False)

