"""Download a safe CSV containing only the signed-in user's records."""

import csv
import io
from datetime import date

from flask import Response, flash, redirect, request, url_for
from flask_login import current_user, login_required

from app.blueprints.reports import reports_bp
from app.extensions import db
from app.models import Transaction


def _safe_csv_text(value):
    """Prefix spreadsheet formula starters to avoid CSV formula injection."""
    text = str(value or "")
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


@reports_bp.get("/export.csv")
@login_required
def export_csv():
    query = db.select(Transaction).where(Transaction.user_id == current_user.id)
    try:
        start_text = request.args.get("start", "")
        end_text = request.args.get("end", "")
        if start_text:
            query = query.where(Transaction.date >= date.fromisoformat(start_text))
        if end_text:
            query = query.where(Transaction.date <= date.fromisoformat(end_text))
    except ValueError:
        flash("Choose valid dates before exporting.", "error")
        return redirect(url_for("transactions.index"))

    rows = db.session.scalars(query.order_by(Transaction.date, Transaction.id)).all()
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Transaction ID", "Date", "Type", "Category", "Amount",
                     "Description", "Payment method"])
    for item in rows:
        writer.writerow([item.id, item.date.isoformat(), item.type, _safe_csv_text(item.category),
                         f"{item.amount:.2f}", _safe_csv_text(item.description),
                         _safe_csv_text(item.payment_method)])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=spendwise-transactions.csv"})
