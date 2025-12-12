radar_state = {
    'targets': [],
    'spectrum': [{'frequency': 100 + i * 25, 'amplitude': 0, 'timestamp': None} for i in range(32)],
    'lastUpdated': None
}

sensor_state = {
    'readings': [],
    'lastUpdated': None
}

logs_state = {
    'entries': []
}

system_state = {
    'jammingActive': False,
    'spoofingActive': False,
    'spoofTarget': 'None',
    'connectionStatus': 'connected',
    'lastDetection': None
}

