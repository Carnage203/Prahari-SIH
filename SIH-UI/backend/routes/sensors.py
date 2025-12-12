from flask import Blueprint
from controllers import sensorController

router = Blueprint('sensors', __name__)
router.add_url_rule('/readings', 'get_sensor_readings', sensorController.get_sensor_readings, methods=['GET'])

