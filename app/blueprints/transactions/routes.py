"""User-owned transaction list, add, edit, delete, and filters."""

import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.transactions import transactions_bp
from app.extensions import db
from app.forms import TransactionForm
from app.models import Transaction
from app.services import check_budget_alerts


def _owned_transaction(transaction_id):
    return db.session.scalar(db.select(Transaction).where(
        Transaction.id == transaction_id, Transaction.user_id == current_user.id
    ))


LEGACY_CSV_PATH = Path(__file__).resolve().parents[3] / "expenses.csv"


@transactions_bp.get("/")
@login_required
def index():
    query = db.select(Transaction).where(Transaction.user_id == current_user.id)
    search = request.args.get("q", "").strip()[:100]
    kind = request.args.get("type", "")
    category = request.args.get("category", "")
    start_text = request.args.get("start", "")
    end_text = request.args.get("end", "")
    if search:
        query = query.where(db.or_(Transaction.description.ilike(f"%{search}%"),
                                   Transaction.category.ilike(f"%{search}%")))
    if kind in ("Income", "Expense"):
        query = query.where(Transaction.type == kind)
    if category:
        query = query.where(Transaction.category == category)
    try:
        if start_text:
            query = query.where(Transaction.date >= date.fromisoformat(start_text))
        if end_text:
            query = query.where(Transaction.date <= date.fromisoformat(end_text))
    except ValueError:
        flash("A date filter was invalid and has been ignored.", "error")
    rows = db.session.scalars(query.order_by(Transaction.date.desc(), Transaction.id.desc())).all()
    categories = db.session.scalars(db.select(Transaction.category).where(
        Transaction.user_id == current_user.id
    ).distinct().order_by(Transaction.category)).all()
    return render_template("transactions/list.html", transactions=rows, categories=categories,
                           search=search, kind=kind, category=category,
                           start_text=start_text, end_text=end_text)


@transactions_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = TransactionForm()
    if form.validate_on_submit():
        transaction = Transaction(
            user_id=current_user.id, type=form.type.data, amount=form.amount.data,
            category=form.category.data, description=form.description.data.strip(),
            date=form.date.data, payment_method=form.payment_method.data,
        )
        db.session.add(transaction)
        db.session.commit()
        check_budget_alerts(current_user.id, transaction.date.strftime("%Y-%m"))
        db.session.commit()
        flash("Transaction saved.", "success")
        return redirect(url_for("transactions.index"))
    if request.method == "GET":
        form.date.data = date.today()
    return render_template("transactions/form.html", form=form, page_title="Add transaction")


@transactions_bp.post("/import-legacy-csv")
@login_required
def import_legacy_csv():
    """Import the old root CSV only after the signed-in user requests it."""
    if current_user.legacy_csv_imported:
        flash("The legacy CSV has already been imported for this account.", "error")
        return redirect(url_for("transactions.index"))
    if not LEGACY_CSV_PATH.exists():
        flash("No legacy expenses.csv was found in the project folder.", "error")
        return redirect(url_for("transactions.index"))

    imported = []
    try:
        with LEGACY_CSV_PATH.open("r", newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                try:
                    row_date = datetime.strptime(str(row.get("date") or ""), "%d-%m-%Y").date()
                    kind = str(row.get("type") or "").strip().title()
                    amount = Decimal(str(row.get("amount") or "")).quantize(Decimal("0.01"))
                    category = str(row.get("category") or "").strip()
                    description = str(row.get("description") or "").strip()
                    if (kind not in ("Income", "Expense") or amount <= 0
                            or amount > Decimal("9999999999.99") or not category):
                        continue
                    imported.append(Transaction(
                        user_id=current_user.id, date=row_date, type=kind, category=category[:60],
                        amount=amount, description=(description or category)[:240],
                        payment_method="Other",
                    ))
                except (InvalidOperation, TypeError, ValueError):
                    continue
    except (OSError, csv.Error) as error:
        flash(f"Could not read the legacy CSV: {error}", "error")
        return redirect(url_for("transactions.index"))

    if not imported:
        flash("The CSV did not contain any valid transactions to import.", "error")
        return redirect(url_for("transactions.index"))
    db.session.add_all(imported)
    current_user.legacy_csv_imported = True
    db.session.commit()
    for row in imported:
        check_budget_alerts(current_user.id, row.date.strftime("%Y-%m"))
    db.session.commit()
    flash(f"Imported {len(imported)} transaction(s) from your existing CSV.", "success")
    return redirect(url_for("transactions.index"))


@transactions_bp.route("/<int:transaction_id>/edit", methods=["GET", "POST"])
@login_required
def edit(transaction_id):
    transaction = _owned_transaction(transaction_id)
    if transaction is None:
        return render_template("errors/404.html"), 404
    form = TransactionForm(obj=transaction)
    if form.validate_on_submit():
        prior_month = transaction.date.strftime("%Y-%m")
        transaction.type = form.type.data
        transaction.amount = form.amount.data
        transaction.category = form.category.data
        transaction.description = form.description.data.strip()
        transaction.date = form.date.data
        transaction.payment_method = form.payment_method.data
        db.session.commit()
        check_budget_alerts(current_user.id, prior_month)
        check_budget_alerts(current_user.id, transaction.date.strftime("%Y-%m"))
        db.session.commit()
        flash("Transaction updated.", "success")
        return redirect(url_for("transactions.index"))
    return render_template("transactions/form.html", form=form, page_title="Edit transaction")


@transactions_bp.post("/<int:transaction_id>/delete")
@login_required
def delete(transaction_id):
    transaction = _owned_transaction(transaction_id)
    if transaction is None:
        return render_template("errors/404.html"), 404
    db.session.delete(transaction)
    db.session.commit()
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions.index"))
