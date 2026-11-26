"""Shared calculations used by dashboards, budgets, and alerts."""

from datetime import date
from decimal import Decimal

from sqlalchemy import func

from app.extensions import db
from app.models import Alert, Budget, Transaction


ZERO = Decimal("0.00")


def current_month_key(today=None):
    return (today or date.today()).strftime("%Y-%m")


def month_bounds(month_key):
    """Return the inclusive first and exclusive first date of next month."""
    year, month = (int(part) for part in month_key.split("-"))
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def transaction_totals(user_id, start=None, end=None):
    """Return Decimal income, expense, and balance for one user's date range."""
    query = db.select(Transaction).where(Transaction.user_id == user_id)
    if start:
        query = query.where(Transaction.date >= start)
    if end:
        query = query.where(Transaction.date < end)
    rows = db.session.scalars(query).all()
    income = sum((row.amount for row in rows if row.type == "Income"), ZERO)
    expenses = sum((row.amount for row in rows if row.type == "Expense"), ZERO)
    return income, expenses, income - expenses


def budget_spending(budget):
    start, end = month_bounds(budget.month)
    query = db.select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        Transaction.user_id == budget.user_id,
        Transaction.type == "Expense",
        Transaction.date >= start,
        Transaction.date < end,
    )
    if budget.category != "Overall":
        query = query.where(Transaction.category == budget.category)
    return Decimal(db.session.scalar(query) or 0)


def check_budget_alerts(user_id, month_key):
    """Create a single in-app alert when a budget first reaches 80% or 100%."""
    budgets = db.session.scalars(db.select(Budget).where(
        Budget.user_id == user_id, Budget.month == month_key
    )).all()
    for budget in budgets:
        spent = budget_spending(budget)
        percent_used = spent / budget.amount * 100
        for threshold in (80, 100):
            if percent_used >= threshold:
                exists = db.session.scalar(db.select(Alert.id).where(
                    Alert.budget_id == budget.id, Alert.threshold == threshold
                ))
                if not exists:
                    scope = "overall" if budget.category == "Overall" else budget.category
                    message = f"{scope} budget is at {percent_used:.0f}% for {budget.month}."
                    db.session.add(Alert(user_id=user_id, budget_id=budget.id,
                                         threshold=threshold, message=message))


def budget_progress(budget):
    spent = budget_spending(budget)
    return spent, min(100, float(spent / budget.amount * 100))
