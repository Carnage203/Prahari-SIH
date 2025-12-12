from datetime import datetime
from models import store

logs_state = store.logs_state

def add_log(message, level='info', system='core'):
    entry = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'message': message,
        'level': level,
        'system': system
    }
    logs_state['entries'].append(entry)
    if len(logs_state['entries']) > 1000:
        logs_state['entries'].pop(0)
    return entry

