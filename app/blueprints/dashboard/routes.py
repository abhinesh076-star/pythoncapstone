"""Home page with real, user-specific money summaries."""

from datetime import date
from decimal import Decimal

from flask import render_template
from flask_login import current_user, login_required

from app.blueprints.dashboard import dashboard_bp
from app.extensions import db
from app.models import Alert, Budget, GoalContribution, SavingsGoal, Transaction
from app.services import budget_progress, current_month_key, month_bounds, transaction_totals


@dashboard_bp.get("/")
@login_required
def home():
    today = date.today()
    month_key = current_month_key(today)
    month_start, month_end = month_bounds(month_key)
    total_income, total_expenses, balance = transaction_totals(current_user.id)
    month_income, month_expenses, _ = transaction_totals(current_user.id, month_start, month_end)
    recent = db.session.scalars(db.select(Transaction).where(
        Transaction.user_id == current_user.id
    ).order_by(Transaction.date.desc(), Transaction.id.desc()).limit(6)).all()
    budgets = db.session.scalars(db.select(Budget).where(
        Budget.user_id == current_user.id, Budget.month == month_key
    )).all()
    budget_cards = [(budget, *budget_progress(budget)) for budget in budgets]
    goals = db.session.scalars(db.select(SavingsGoal).where(
        SavingsGoal.user_id == current_user.id
    ).order_by(SavingsGoal.deadline.asc().nullslast()).limit(3)).all()
    total_goal_savings = db.session.scalar(db.select(db.func.coalesce(
        db.func.sum(GoalContribution.amount), 0
    )).join(SavingsGoal).where(SavingsGoal.user_id == current_user.id)) or Decimal("0.00")
    alerts = db.session.scalars(db.select(Alert).where(
        Alert.user_id == current_user.id
    ).order_by(Alert.created_at.desc()).limit(5)).all()
    return render_template(
        "dashboard.html", total_income=total_income, total_expenses=total_expenses,
        balance=balance, month_income=month_income, month_expenses=month_expenses,
        recent=recent, budgets=budget_cards, goals=goals, alerts=alerts,
        total_goal_savings=total_goal_savings,
        today=today, month_key=month_key,
    )
