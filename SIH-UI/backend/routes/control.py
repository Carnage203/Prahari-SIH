from flask import Blueprint
from controllers import droneController

router = Blueprint('control', __name__)

router.add_url_rule('/detection/status', 'get_detection_status', droneController.get_detection_status, methods=['GET'])
router.add_url_rule('/jamming/toggle', 'toggle_jamming', droneController.toggle_jamming, methods=['POST'])
router.add_url_rule('/spoofing/toggle', 'toggle_spoofing', droneController.toggle_spoofing, methods=['POST'])

