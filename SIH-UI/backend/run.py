#!/usr/bin/env python
"""
Run script for Flask-SocketIO server
DO NOT use uvicorn - Flask-SocketIO requires eventlet WSGI server
"""
import os
import sys

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import and run server
from server import app, socketio

if __name__ == '__main__':
    port = int(os.getenv('PORT', 4000))
    print(f'🚀 Starting Anti-Drone backend on port {port}')
    print('⚠️  DO NOT use uvicorn - Flask-SocketIO uses eventlet WSGI server')
    print('=' * 60)
    socketio.run(app, host='0.0.0.0', port=port, debug=False, use_reloader=False)

