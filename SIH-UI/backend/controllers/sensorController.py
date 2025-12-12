from flask import jsonify
from models import store

sensor_state = store.sensor_state

def get_sensor_readings():
    return jsonify({
        'readings': sensor_state['readings'],
        'lastUpdated': sensor_state['lastUpdated']
    })

