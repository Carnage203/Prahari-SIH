from flask import request
from flask_socketio import emit
from models import store
from services import logger

system_state = store.system_state
add_log = logger.add_log

def init_socket(socketio):
    @socketio.on('connect')
    def handle_connect(auth):
        socket_id = request.sid
        add_log(f'Client connected: {socket_id}', 'info', 'socket')
        emit('jammingStatus', {'active': system_state['jammingActive'], 'power': system_state.get('jammingPower', 35)})
        emit('spoofingStatus', {'active': system_state['spoofingActive'], 'target': system_state['spoofTarget']})

    @socketio.on('toggleJamming')
    def handle_toggle_jamming(payload):
        active = bool(payload.get('active') if payload else False)
        power = payload.get('power') if payload else None
        system_state['jammingActive'] = active
        if power is not None:
            system_state['jammingPower'] = max(0, min(100, float(power)))
        else:
            system_state['jammingPower'] = system_state.get('jammingPower', 35)
        socketio.emit('jammingStatus', {'active': system_state['jammingActive'], 'power': system_state['jammingPower']})
        add_log(f"Jamming {'enabled' if system_state['jammingActive'] else 'disabled'}", 'info', 'control')

    @socketio.on('toggleSpoofing')
    def handle_toggle_spoofing(payload):
        active = bool(payload.get('active') if payload else False)
        target = payload.get('target') if payload else None
        system_state['spoofingActive'] = active
        system_state['spoofTarget'] = target if target else system_state.get('spoofTarget', 'None')
        socketio.emit('spoofingStatus', {'active': system_state['spoofingActive'], 'target': system_state['spoofTarget']})
        add_log(f"Spoofing {'enabled' if system_state['spoofingActive'] else 'disabled'} ({system_state['spoofTarget']})", 'info', 'control')

    @socketio.on('disconnect')
    def handle_disconnect():
        socket_id = request.sid
        add_log(f'Client disconnected: {socket_id}', 'info', 'socket')

