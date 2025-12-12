from flask import jsonify, request
from models import store

system_state = store.system_state

def get_detection_status():
    last_detection = system_state.get('lastDetection')
    return jsonify({
        'detected': bool(last_detection and last_detection.get('detected')) if last_detection else False,
        'confidence': last_detection.get('confidence', 0) if last_detection else 0,
        'signalDetected': bool(last_detection and last_detection.get('signalDetected')) if last_detection else False,
        'lastUpdated': last_detection.get('timestamp') if last_detection else None
    })

def toggle_jamming():
    data = request.get_json() or {}
    active = bool(data.get('active'))
    power = data.get('power')
    system_state['jammingActive'] = active
    if power is not None:
        system_state['jammingPower'] = max(0, min(100, float(power)))
    else:
        system_state['jammingPower'] = system_state.get('jammingPower', 35)
    return jsonify({
        'jammingActive': system_state['jammingActive'],
        'jammingPower': system_state['jammingPower']
    })

def toggle_spoofing():
    data = request.get_json() or {}
    active = bool(data.get('active'))
    target = data.get('target')
    system_state['spoofingActive'] = active
    system_state['spoofTarget'] = target if target else system_state.get('spoofTarget', 'None')
    return jsonify({
        'spoofingActive': system_state['spoofingActive'],
        'spoofTarget': system_state['spoofTarget']
    })

