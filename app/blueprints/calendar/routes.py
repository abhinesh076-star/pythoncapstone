"""FullCalendar page and a user-scoped events endpoint."""

from datetime import date

from flask import jsonify, render_template, request
from flask_login import current_user, login_required

from app.blueprints.calendar import calendar_bp
from app.extensions import db
from app.models import Transaction


@calendar_bp.get("/calendar")
@login_required
def page():
    return render_template("calendar.html")


@calendar_bp.get("/api/calendar")
@login_required
def events():
    """Return the visible calendar range without exposing other users' data."""
    query = db.select(Transaction).where(Transaction.user_id == current_user.id)
    try:
        start_text = request.args.get("start", "")[:10]
        end_text = request.args.get("end", "")[:10]
        if start_text:
            query = query.where(Transaction.date >= date.fromisoformat(start_text))
        if end_text:
            query = query.where(Transaction.date < date.fromisoformat(end_text))
    except ValueError:
        return jsonify({"error": "Invalid date range."}), 400
    rows = db.session.scalars(query.order_by(Transaction.date)).all()
    return jsonify([{
        "id": row.id,
        "title": f"{row.type}: {row.category} · ₹{row.amount:,.2f}",
        "start": row.date.isoformat(),
        "backgroundColor": "#18845F" if row.type == "Income" else "#D85F6A",
        "borderColor": "#18845F" if row.type == "Income" else "#D85F6A",
        "extendedProps": {"description": row.description, "payment": row.payment_method,
                           "type": row.type, "amount": str(row.amount)},
    } for row in rows])
