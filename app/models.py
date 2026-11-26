"""Database tables for accounts and personal finance records."""

from datetime import date, datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    legacy_csv_imported = db.Column(db.Boolean, default=False, nullable=False)

    transactions = db.relationship("Transaction", backref="user", cascade="all, delete-orphan")
    budgets = db.relationship("Budget", backref="user", cascade="all, delete-orphan")
    savings_goals = db.relationship("SavingsGoal", backref="user", cascade="all, delete-orphan")
    alerts = db.relationship("Alert", backref="user", cascade="all, delete-orphan")

    def set_password(self, password):
        """Store a one-way password hash, never the original password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    type = db.Column(db.String(10), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    description = db.Column(db.String(240), nullable=False, default="")
    payment_method = db.Column(db.String(40), nullable=False, default="Other")
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        db.CheckConstraint("type IN ('Income', 'Expense')", name="valid_transaction_type"),
        db.CheckConstraint("amount > 0", name="positive_transaction_amount"),
    )


class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    month = db.Column(db.String(7), nullable=False, index=True)  # YYYY-MM
    category = db.Column(db.String(60), nullable=False, default="Overall")
    amount = db.Column(db.Numeric(12, 2), nullable=False)

    alerts = db.relationship("Alert", backref="budget", cascade="all, delete-orphan")
    __table_args__ = (
        db.UniqueConstraint("user_id", "month", "category", name="one_budget_per_category_month"),
        db.CheckConstraint("amount > 0", name="positive_budget_amount"),
    )


class SavingsGoal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    target_amount = db.Column(db.Numeric(12, 2), nullable=False)
    deadline = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    contributions = db.relationship("GoalContribution", backref="goal", cascade="all, delete-orphan", order_by="GoalContribution.created_at.desc()")
    __table_args__ = (db.CheckConstraint("target_amount > 0", name="positive_goal_target"),)

    @property
    def saved_amount(self):
        return sum((item.amount for item in self.contributions), Decimal("0.00"))

    @property
    def progress_percent(self):
        if not self.target_amount:
            return 0
        return min(100, float(self.saved_amount / self.target_amount * 100))


class GoalContribution(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("savings_goal.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    note = db.Column(db.String(200), nullable=False, default="")
    date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (db.CheckConstraint("amount > 0", name="positive_contribution_amount"),)


class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    budget_id = db.Column(db.Integer, db.ForeignKey("budget.id", ondelete="CASCADE"), nullable=False)
    threshold = db.Column(db.Integer, nullable=False)  # 80 or 100 percent
    message = db.Column(db.String(240), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("budget_id", "threshold", name="one_alert_per_budget_threshold"),
        db.CheckConstraint("threshold IN (80, 100)", name="valid_alert_threshold"),
    )
