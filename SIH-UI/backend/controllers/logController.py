from flask import jsonify
from models import store

logs_state = store.logs_state

def get_recent_logs():
    return jsonify({'logs': list(reversed(logs_state['entries'][-200:]))})

