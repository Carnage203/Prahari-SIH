from flask import jsonify
from models import store

radar_state = store.radar_state

def get_current_radar():
    return jsonify({
        'targets': radar_state['targets'],
        'spectrum': radar_state['spectrum'],
        'lastUpdated': radar_state['lastUpdated']
    })

