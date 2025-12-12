from flask import Blueprint
from controllers import logController

router = Blueprint('logs', __name__)
router.add_url_rule('/recent', 'get_recent_logs', logController.get_recent_logs, methods=['GET'])

