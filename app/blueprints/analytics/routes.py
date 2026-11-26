"""Analytics page and Chart.js data endpoint."""

from datetime import date, timedelta

from flask import jsonify, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func

from app.blueprints.analytics import analytics_bp
from app.extensions import db
from app.models import Transaction


@analytics_bp.get("/analytics")
@login_required
def page():
    return render_template("analytics.html")


@analytics_bp.get("/api/analytics")
@login_required
def data():
    today = date.today()
    first_month = today.replace(day=1)
    six_month_start = (first_month - timedelta(days=5)).replace(day=1)
    requested_start = None
    requested_end = None
    try:
        request_start = request.args.get("start", "")
        request_end = request.args.get("end", "")
        if request_start:
            requested_start = date.fromisoformat(request_start)
        if request_end:
            requested_end = date.fromisoformat(request_end)
        if requested_start and requested_end and requested_start > requested_end:
            return jsonify({"error": "Start date must be before end date."}), 400
    except ValueError:
        return jsonify({"error": "Invalid date filter."}), 400

    month_start = requested_start or six_month_start
    month_query = db.select(Transaction).where(
        Transaction.user_id == current_user.id,
        Transaction.date >= month_start,
    )
    if requested_end:
        month_query = month_query.where(Transaction.date <= requested_end)
    month_rows = db.session.scalars(month_query.order_by(Transaction.date)).all()
    months = {}
    for item in month_rows:
        month = item.date.strftime("%Y-%m")
        months.setdefault(month, {"Income": 0.0, "Expense": 0.0})[item.type] += float(item.amount)

    category_query = db.select(
        Transaction.category, func.sum(Transaction.amount)
    ).where(
        Transaction.user_id == current_user.id, Transaction.type == "Expense"
    )
    if requested_start:
        category_query = category_query.where(Transaction.date >= requested_start)
    if requested_end:
        category_query = category_query.where(Transaction.date <= requested_end)
    category_rows = db.session.execute(category_query.group_by(Transaction.category).order_by(func.sum(Transaction.amount).desc())).all()

    trend_start = requested_start or today - timedelta(days=29)
    trend_query = db.select(
        Transaction.date, func.sum(Transaction.amount)
    ).where(
        Transaction.user_id == current_user.id, Transaction.type == "Expense",
        Transaction.date >= trend_start,
    )
    if requested_end:
        trend_query = trend_query.where(Transaction.date <= requested_end)
    daily_rows = db.session.execute(trend_query.group_by(Transaction.date).order_by(Transaction.date)).all()

    return jsonify({
        "categories": {"labels": [row[0] for row in category_rows],
                       "values": [float(row[1]) for row in category_rows]},
        "months": {"labels": list(months),
                   "income": [months[key]["Income"] for key in months],
                   "expenses": [months[key]["Expense"] for key in months]},
        "trend": {"labels": [row[0].isoformat() for row in daily_rows],
                  "values": [float(row[1]) for row in daily_rows]},
    })
