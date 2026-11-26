from flask import Blueprint

calendar_bp = Blueprint("calendar", __name__)

from app.blueprints.calendar import routes  # noqa: E402,F401
