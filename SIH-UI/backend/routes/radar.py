from flask import Blueprint
from controllers import radarController

router = Blueprint('radar', __name__)
router.add_url_rule('/current', 'get_current_radar', radarController.get_current_radar, methods=['GET'])

