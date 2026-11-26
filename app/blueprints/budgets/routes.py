"""Monthly overall and category budget management."""

from datetime import date

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.budgets import budgets_bp
from app.extensions import db
from app.forms import BudgetForm
from app.models import Alert, Budget
from app.services import budget_progress, check_budget_alerts, current_month_key


def _owned_budget(budget_id):
    return db.session.scalar(db.select(Budget).where(
        Budget.id == budget_id, Budget.user_id == current_user.id
    ))


@budgets_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    form = BudgetForm()
    if request.method == "GET":
        form.month.data = current_month_key()
    if form.validate_on_submit():
        budget = db.session.scalar(db.select(Budget).where(
            Budget.user_id == current_user.id,
            Budget.month == form.month.data,
            Budget.category == form.category.data,
        ))
        if budget is None:
            budget = Budget(user_id=current_user.id, month=form.month.data,
                            category=form.category.data, amount=form.amount.data)
            db.session.add(budget)
        else:
            budget.amount = form.amount.data
        db.session.commit()
        check_budget_alerts(current_user.id, budget.month)
        db.session.commit()
        flash("Budget saved.", "success")
        return redirect(url_for("budgets.index"))
    budgets = db.session.scalars(db.select(Budget).where(
        Budget.user_id == current_user.id
    ).order_by(Budget.month.desc(), Budget.category)).all()
    rows = [(budget, *budget_progress(budget)) for budget in budgets]
    return render_template("budgets/index.html", form=form, budgets=rows)


@budgets_bp.route("/<int:budget_id>/edit", methods=["GET", "POST"])
@login_required
def edit(budget_id):
    budget = _owned_budget(budget_id)
    if budget is None:
        return render_template("errors/404.html"), 404
    form = BudgetForm(obj=budget)
    if form.validate_on_submit():
        duplicate = db.session.scalar(db.select(Budget.id).where(
            Budget.user_id == current_user.id, Budget.month == form.month.data,
            Budget.category == form.category.data, Budget.id != budget.id
        ))
        if duplicate:
            flash("A budget for that category and month already exists.", "error")
        else:
            budget.month, budget.category, budget.amount = form.month.data, form.category.data, form.amount.data
            db.session.commit()
            check_budget_alerts(current_user.id, budget.month)
            db.session.commit()
            flash("Budget updated.", "success")
            return redirect(url_for("budgets.index"))
    return render_template("budgets/form.html", form=form, page_title="Edit budget")


@budgets_bp.post("/<int:budget_id>/delete")
@login_required
def delete(budget_id):
    budget = _owned_budget(budget_id)
    if budget is None:
        return render_template("errors/404.html"), 404
    db.session.delete(budget)
    db.session.commit()
    flash("Budget deleted.", "success")
    return redirect(url_for("budgets.index"))


@budgets_bp.post("/alerts/<int:alert_id>/read")
@login_required
def mark_alert_read(alert_id):
    alert = db.session.scalar(db.select(Alert).where(
        Alert.id == alert_id, Alert.user_id == current_user.id
    ))
    if alert:
        alert.is_read = True
        db.session.commit()
    return redirect(request.referrer or url_for("dashboard.home"))
