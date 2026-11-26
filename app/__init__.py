"""Application factory and blueprint registration."""

from pathlib import Path
from datetime import date

from flask import Flask

from app.extensions import csrf, db, login_manager


def create_app(config_override=None):
    """Create the Flask app, initialize extensions, and prepare SQLite safely."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object("config.Config")
    if config_override:
        app.config.update(config_override)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to view your account."

    from app import models  # noqa: F401 - make model tables available to create_all
    from app.blueprints.auth import auth_bp
    from app.blueprints.budgets import budgets_bp
    from app.blueprints.calendar import calendar_bp
    from app.blueprints.dashboard import dashboard_bp
    from app.blueprints.goals import goals_bp
    from app.blueprints.reports import reports_bp
    from app.blueprints.transactions import transactions_bp
    from app.blueprints.analytics import analytics_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(reports_bp)

    @app.template_filter("money")
    def money_filter(value):
        return f"₹{value:,.2f}"

    @app.context_processor
    def inject_today():
        return {"now_date": date.today()}

    with app.app_context():
        # create_all adds missing tables and keeps existing rows; it does not reset the DB.
        db.create_all()

    return app


@login_manager.user_loader
def load_user(user_id):
    from app.models import User

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
